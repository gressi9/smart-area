# modules/negotiation.py

import geopandas as gpd
import rasterio as rio
import numpy as np
import pandas as pd
from shapely.geometry import mapping
from rasterio.mask import mask
from collections import Counter
from typing import Dict, TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from src.main import Main

# import custom utility functions
from core.utils import (
    create_raster,
    validate_inputs,
    make_path,
)

from pipeline import pipeline_step


class Negotiation:
    def __init__(self, main: "Main"):
        self.main = main

    @pipeline_step(
        output="{restriction_path}shapes/{short}_{energy}_restriction_numerical_{how}.shp",
        deps=["res.merge_full_restriction_map"],
    )
    def prepare_shape_restriction_numerical(
        self,
        energy: str,
        how: str,
        save: bool = False,
    ) -> str:
        # validate inputs
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        validate_inputs(
            how,
            ["100", "1"],
            "how",
        )
        save_fn = make_path(
            self.main.outpaths,
            "restriction",
            f"shapes/{self.main.short}_{energy}_restriction_numerical_{how}",
            "shp",
        )
        # create file paths
        shp_path = make_path(
            self.main.outpaths,
            "restriction",
            f"shapes/{self.main.short}_{energy}_merged_full",
            "shp",
        )
        # read shapefile
        shp = gpd.read_file(shp_path)
        # map status to numerical values
        if how == "100":
            numerical_dict = {
                "exc": 100,
                "res": 200,
                "free": 300,
            }
        elif how == "1":
            numerical_dict = {
                "exc": 1,
                "res": 2,
                "free": 3,
            }

        shp["status"] = shp["status"].map(numerical_dict)  # type: ignore

        if save:
            shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")

        return save_fn

    @pipeline_step(
        output="{restriction_path}raster/{short}_{energy}_restriction_numerical_{how}.tif",
        deps=["prepare_shape_restriction_numerical"],
    )
    def rasterize_shape_restrictions(
        self,
        energy: str,
        how: str,
        save: bool = False,
    ) -> str:
        # validate inputs
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        validate_inputs(
            how,
            ["100", "1"],
            "how",
        )
        # create file paths
        save_fn = make_path(
            self.main.outpaths,
            "restriction",
            f"raster/{self.main.short}_{energy}_restriction_numerical_{how}",
            "tif",
        )
        # read shapefiles
        aoi = gpd.read_file(self.main.filepaths["aoi"])
        shp_path = make_path(
            self.main.outpaths,
            "restriction",
            f"shapes/{self.main.short}_{energy}_restriction_numerical_{how}",
            "shp",
        )
        shp = gpd.read_file(shp_path)
        # save as raster
        if save:
            raster_restriction = create_raster(
                shp,
                "status",
                save_fn,
                aoi,
                100,
                self.main.crs,
                True,
            )

        return save_fn

    def _agreement_output(
        self,
        energy: str,
        res_to_create: Optional[str] = None,
        **kwargs,
    ) -> str:
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        restriction_suffix = f"_{res_to_create}" if res_to_create else ""
        save_fn = make_path(
            self.main.outpaths,
            "restriction",
            f"raster/raster_endprodukt/{self.main.short}_{energy}_agreement{restriction_suffix}",
            "tif",
        )
        return save_fn

    @pipeline_step(
        output=lambda self, **kw: self._agreement_output(**kw),
        deps=[
            {
                "name": "rasterize_shape_restrictions",
                "args": {"how": "100"},
            },
            {
                "name": "raster.raster_mean",
                "args": {
                    "slice_name": "landscapes",
                    "group": "landscapes",
                },
            },
            {
                "name": "res.overlay_shapes_restriction",
            },
        ],
    )
    def agreement(
        self,
        energy: str,
        res_to_create: Optional[str] = None,
        save: bool = False,
    ) -> str:
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        if res_to_create:
            validate_inputs(
                res_to_create,
                self.main.ls.key_list_restrictions,
                "res_to_create",
            )

        restriction_suffix = f"_{res_to_create}" if res_to_create else ""

        save_fn = make_path(
            self.main.outpaths,
            "restriction",
            f"raster/raster_endprodukt/{self.main.short}_{energy}_agreement{restriction_suffix}",
            "tif",
        )

        if res_to_create:
            # agreement for a single restriction (clip the mean raster by shape)
            raster_path = make_path(
                self.main.outpaths,
                "raster",
                f"raster_final/{self.main.short}_landscapes_{energy}_mean",
                "tif",
            )
            shape_path = make_path(
                self.main.outpaths,
                "restriction",
                f"shapes/{self.main.short}_{energy}_{res_to_create}_overlay",
                "shp",
            )

            shp = gpd.read_file(shape_path)

            with rio.open(raster_path) as src:
                shapes = [mapping(geom) for geom in shp.geometry]
                out_image, out_transform = mask(src, shapes, crop=True)
                out_meta = src.meta.copy()
                out_meta.update(
                    {
                        "driver": "GTiff",
                        "height": out_image.shape[1],
                        "width": out_image.shape[2],
                        "transform": out_transform,
                    }
                )

            if save:
                with rio.open(save_fn, "w", **out_meta) as dest:
                    dest.write(out_image)
            return save_fn

        else:
            # merged agreement across entire AOI
            raster_survey_path = make_path(
                self.main.outpaths,
                "raster",
                f"raster_final/{self.main.short}_landscapes_{energy}_mean",
                "tif",
            )
            raster_restriction_path = make_path(
                self.main.outpaths,
                "restriction",
                f"raster/{self.main.short}_{energy}_restriction_numerical_100",
                "tif",
            )

            with rio.open(raster_survey_path) as src1, rio.open(
                raster_restriction_path
            ) as src2:
                raster_survey = src1.read(1)
                raster_restrictions = src2.read(1)
                nodata_survey = src1.nodata if src1.nodata is not None else 0
                nodata_restrictions = src2.nodata if src2.nodata is not None else 0

                # Create the combined raster with the desired logic
                raster_combined = np.where(
                    (raster_survey == nodata_survey)
                    | (raster_restrictions == nodata_restrictions),
                    nodata_survey,  # If either raster is nodata → assign nodata
                    np.where(
                        raster_restrictions == 0,
                        0,  # If raster_restrictions is 0 → assign 0
                        raster_survey
                        + raster_restrictions,  # Otherwise, add the values
                    ),
                )

            # Get the meta from one of the source rasters and ensure nodata set
            with rio.open(raster_survey_path) as src:
                meta = src.meta.copy()
                meta.update({"nodata": 0, "dtype": "uint16"})

            if save:
                with rio.open(save_fn, "w", **meta) as dst:
                    dst.write(raster_combined, 1)

            return save_fn

    @pipeline_step(
        output="{raster_path}raster_endprodukt/{short}_landscapes_{energy}_classified.tif",
        deps=[
            {
                "name": "raster.raster_mean",
                "args": {"group": "landscapes"},
            },
        ],
    )
    def classify_raster_survey(
        self,
        energy: str,
        save: bool = False,
    ) -> str:
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )

        save_fn = make_path(
            self.main.outpaths,
            "raster",
            f"raster_endprodukt/{self.main.short}_landscapes_{energy}_classified",
            "tif",
        )

        raster_path = make_path(
            self.main.outpaths,
            "raster",
            f"raster_final/{self.main.short}_landscapes_{energy}_mean",
            "tif",
        )

        # Define classification bins (thresholds)
        bins = [33.33, 66.66, 100]  # Values at bin edges
        class_values = [1, 2, 3]  # Class labels

        with rio.open(raster_path) as src:
            raster = src.read(1)
            classified_raster = np.digitize(raster, bins, right=True) + 1

            # Ensure NoData is correctly assigned
            classified_raster[np.isnan(raster)] = 0  # Replace NaNs with nodata value

            out_meta = src.meta.copy()
            out_meta.update({"dtype": "uint8", "nodata": 0})
        if save:
            with rio.open(save_fn, "w", **out_meta) as dest:
                dest.write(classified_raster, 1)

        return save_fn

    @pipeline_step(
        output={
            "match": "{restriction_path}raster/raster_endprodukt/{short}_{energy}_match_categorical.tif",
            "comparison": "{restriction_path}raster/raster_endprodukt/{short}_{energy}_comparison_categorical.tif",
            "csv": "{excel_path}{short}_{energy}_comparison_difference_survey_restriction.csv",
        },
        deps=[
            {
                "name": "classify_raster_survey",
            },
            {
                "name": "rasterize_shape_restrictions",
                "args": {"how": "1"},
            },
        ],
    )
    def comparison(
        self,
        energy: str,
        save: bool = False,
    ) -> Dict[str, str]:
        """
        Compare classified survey raster and numeric restriction raster.

        Behavior:
        - Compute two outputs:
            * match raster (0/1/2 logic)
            * encoded pair raster (r1*10 + r2)
        - Save rasters and a CSV summary if save=True.
        """
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        results = {}
        # output files
        save_fn_match = make_path(
            self.main.outpaths,
            "restriction",
            f"raster/raster_endprodukt/{self.main.short}_{energy}_match_categorical",
            "tif",
        )
        results["match"] = save_fn_match
        save_fn_comparison = make_path(
            self.main.outpaths,
            "restriction",
            f"raster/raster_endprodukt/{self.main.short}_{energy}_comparison_categorical",
            "tif",
        )
        results["comparison"] = save_fn_comparison
        csv_fn = make_path(
            self.main.outpaths,
            "excel",
            f"{self.main.short}_{energy}_comparison_difference_survey_restriction",
            "csv",
        )
        results["csv"] = csv_fn

        # required source rasters
        raster_survey_path = make_path(
            self.main.outpaths,
            "raster",
            f"raster_endprodukt/{self.main.short}_landscapes_{energy}_classified",
            "tif",
        )
        raster_restrictions_path = make_path(
            self.main.outpaths,
            "restriction",
            f"raster/{self.main.short}_{energy}_restriction_numerical_1",
            "tif",
        )

        # read rasters and metadata
        with rio.open(raster_survey_path) as src1, rio.open(
            raster_restrictions_path
        ) as src2:
            raster1 = src1.read(1)
            raster2 = src2.read(1)

            # determine nodata values (fallback to 0)
            nodata1 = src1.nodata if src1.nodata is not None else 0
            nodata2 = src2.nodata if src2.nodata is not None else 0

            # replace NaNs with nodata
            raster1 = np.where(np.isnan(raster1), nodata1, raster1)
            raster2 = np.where(np.isnan(raster2), nodata2, raster2)

            out_meta = src1.meta.copy()
            out_meta.update({"dtype": "uint8", "nodata": int(nodata1)})

        # shape check
        if raster1.shape != raster2.shape:
            raise ValueError(
                f"Rasters have different dimensions: {raster1.shape} vs {raster2.shape}"
            )

        # compute outputs
        match_raster = np.where(
            (raster1 == nodata1) | (raster2 == nodata2),
            nodata1,
            np.where(raster1 == raster2, 2, 1),
        ).astype(np.uint8)

        comparison_raster = np.where(
            (raster1 == nodata1) | (raster2 == nodata2),
            nodata1,
            (raster1 * 10 + raster2),
        ).astype(np.uint8)

        # save rasters if requested
        if save:
            with rio.open(save_fn_match, "w", **out_meta) as dest:
                dest.write(match_raster, 1)

            with rio.open(save_fn_comparison, "w", **out_meta) as dest:
                dest.write(comparison_raster, 1)

        # build summary table of pairwise counts
        flat_r1 = raster1.ravel()
        flat_r2 = raster2.ravel()
        valid_mask = (
            (flat_r1 != nodata1)
            & (flat_r2 != nodata2)
            & ~((flat_r1 == 0) & (flat_r2 == 0))
        )
        pairs = Counter(zip(flat_r1[valid_mask], flat_r2[valid_mask]))

        summary_df = pd.DataFrame(list(pairs.items()), columns=["Value Pair", "Count"])
        if not summary_df.empty:
            summary_df[["Raster_Survey_Value", "Raster_Restriction_Value"]] = (
                pd.DataFrame(summary_df["Value Pair"].tolist(), index=summary_df.index)
            )
            summary_df = summary_df.drop(columns=["Value Pair"])
            summary_df = summary_df.dropna()
            # convert to int where possible
            summary_df = summary_df.astype(
                {"Raster_Survey_Value": int, "Raster_Restriction_Value": int}
            )
            summary_df = summary_df[
                summary_df["Raster_Restriction_Value"] != 0
            ].reset_index(drop=True)
            summary_df.sort_values(
                by=["Raster_Survey_Value", "Raster_Restriction_Value"], inplace=True
            )
        else:
            summary_df = pd.DataFrame(
                columns=["Raster_Survey_Value", "Raster_Restriction_Value", "Count"]
            )
        print(summary_df)
        if save:
            summary_df.to_csv(csv_fn, index=False)

        return results
