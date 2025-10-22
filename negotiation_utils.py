# negotiation_utils.py

import geopandas as gpd
import rasterio as rio
import numpy as np
import pandas as pd
from shapely.geometry import mapping
from rasterio.mask import mask
from collections import Counter
import time
from typing import Literal, TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from main import Main

# import custom utility functions
from utils import (
    print_save_message,
    check_existing_directory,
    create_raster,
    overwrite_check,
)


class NegotiationUtils:
    def __init__(self, main: "Main"):
        self.main = main

    def prepare_shape_restriction_numerical(
        self,
        energy: str,
        how: Literal["100", "1"],
        save: bool = False,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ):
        if energy not in self.main.energy:
            raise ValueError(
                f"Invalid value for energy: {energy}.\n\nExpected one of {self.main.energy}"
            )
        save_fn = f"{self.main.outpaths['restriction']}shapes/{self.main.short}_{energy}_restriction_numerical_{how}.shp"
        if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
            shp = gpd.read_file(save_fn)
            return shp

        start_time = time.perf_counter()
        shp_restrictions = self.main.restrictions.merge_full_restriction_map(
            energy=energy,
            scenario=None,  # maybe implement scenarios for negotiation maps?
            save=True,
            plotter=False,
            silent=True,
            overwrite=False,
            overwrite_all=False,
        )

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

        shp_restrictions["status"] = shp_restrictions["status"].map(numerical_dict)  # type: ignore

        if save:
            check_existing_directory(save_fn)
            shp_restrictions.to_file(save_fn, driver="ESRI Shapefile", mode="w")

        print_save_message(save_fn, start_time, save)

        return shp_restrictions

    def rasterize_shape_restrictions(
        self,
        energy: str,
        scenario: Optional[str],
        how: Literal["100", "1"],
        save: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ):
        save_fn = f"{self.main.outpaths['restriction']}raster/{self.main.short}_{energy}_restriction_numerical_{how}.tif"
        if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
            with rio.open(save_fn) as src:
                raster = src.read(1)
            return raster

        start_time = time.perf_counter()
        aoi = gpd.read_file(self.main.filepaths["aoi"])
        shp_complete = self.prepare_shape_restriction_numerical(
            energy,
            how=how,
            save=True,
            silent=True,
            overwrite=overwrite_all,
            overwrite_all=overwrite_all,
        )

        if save:
            check_existing_directory(save_fn)
            raster_restriction = create_raster(
                shp_complete,
                "status",
                save_fn,
                aoi,
                100,
                self.main.crs,
                True,
            )

        print_save_message(save_fn, start_time, save)

        return raster_restriction

    def agreement(
        self,
        energy: str,
        save: bool = False,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ):
        save_fn = f"{self.main.outpaths['restriction']}raster/raster_endprodukt/{self.main.short}_{energy}_merged_agreement.tif"

        if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
            with rio.open(save_fn) as src:
                raster = src.read(1)
            return raster

        start_time = time.perf_counter()
        raster_survey_path = f"{self.main.outpaths['raster']}raster_final/{self.main.short}_landscapes_{energy}_mean.tif"
        raster_restriction_path = f"{self.main.outpaths['restriction']}raster/{self.main.short}_{energy}_restriction_numerical_100.tif"
        with rio.open(raster_survey_path) as src1, rio.open(
            raster_restriction_path
        ) as src2:
            raster_survey = src1.read(1)
            raster_restrictions = src2.read(1)
            nodata_survey = src1.nodata
            nodata_restrictions = src2.nodata

            # Create the combined raster with the desired logic
            raster_combined = np.where(
                (raster_survey == nodata_survey)
                | (raster_restrictions == nodata_restrictions),
                nodata_survey,  # If either raster is nodata → assign nodata
                np.where(
                    raster_restrictions == 0,
                    0,  # If raster_restrictions is 0 → assign 0
                    raster_survey + raster_restrictions,  # Otherwise, add the values
                ),
            )

        # Get the meta from one of the source rasters
        with rio.open(
            f"{self.main.outpaths['raster']}raster_final/{self.main.short}_landscapes_{energy}_mean.tif"
        ) as src:
            meta = src.meta.copy()
            meta.update({"nodata": 0})

        if save:
            check_existing_directory(save_fn)
            with rio.open(save_fn, "w", **meta) as dst:
                dst.write(raster_combined, 1)

        print_save_message(save_fn, start_time, save)

        return raster_combined

    def agreement_single(
        self,
        energy: str,
        restriction: str,
        save: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ):
        save_fn = f"{self.main.outpaths['restriction']}raster/raster_endprodukt/{self.main.short}_{energy}_{restriction}_agreement.tif"
        check_existing_directory(save_fn)
        raster_path = f"{self.main.outpaths['raster']}raster_final/{self.main.short}_landscapes_{energy}_mean.tif"
        shape_path = f"{self.main.outpaths['restriction']}shapes/{self.main.short}_{energy}_{restriction}_overlay.shp"

        if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
            with rio.open(save_fn) as src:
                raster = src.read(1)
            return raster

        start_time = time.perf_counter()
        gdf = gpd.read_file(shape_path)

        with rio.open(raster_path) as src:
            shapes = [
                mapping(geom) for geom in gdf.geometry
            ]  # convert the geometry to GeoJSON format
            out_image, out_transform = mask(src, shapes, crop=True)  # clip the raster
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
        print_save_message(save_fn, start_time, save)

    def classify_raster_survey(
        self,
        energy: str,
        save: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ):
        save_fn = f"{self.main.outpaths['raster']}raster_endprodukt/{self.main.short}_landscapes_{energy}_classified.tif"
        check_existing_directory(save_fn)
        raster_path = f"{self.main.outpaths['raster']}raster_final/{self.main.short}_landscapes_{energy}_mean.tif"

        if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
            with rio.open(save_fn) as src:
                raster = src.read(1)
            return raster

        start_time = time.perf_counter()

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

        print_save_message(save_fn, start_time, save)

    def comparison(self, energy: str):
        save_fn_match = f"{self.main.outpaths['restriction']}raster/raster_endprodukt/{self.main.short}_{energy}_match_categorical.tif"
        save_fn_comparison = f"{self.main.outpaths['restriction']}raster/raster_endprodukt/{self.main.short}_{energy}_comparison_categorical.tif"
        check_existing_directory(save_fn_match)
        check_existing_directory(save_fn_comparison)
        # File paths
        raster_survey_path = f"{self.main.outpaths['raster']}raster_endprodukt/{self.main.short}_landscapes_{energy}_classified.tif"  # Contains values [1,2,3]
        raster_restrictions_path = f"{self.main.outpaths['restriction']}raster/{self.main.short}_{energy}_restriction_numerical_1.tif"  # Contains values [0,1,2,3]

        # Open both rasters
        with rio.open(
            raster_survey_path,
            "r+",
        ) as src1, rio.open(
            raster_restrictions_path,
            "r+",
        ) as src2:
            if src2.nodata is None or np.isnan(src2.nodata):
                src2.nodata = 0
            # Read raster data
            raster1 = src1.read(1)  # First raster survey
            raster2 = src2.read(1)  # Second raster restrictions
            raster2 = np.where(np.isnan(raster2), 0, raster2)

            # Get nodata values
            nodata1 = src1.nodata
            nodata2 = src2.nodata

            print(f"NoData value for raster_survey: {src1.nodata}")
            print(f"Metadata for raster_survey: {src1.meta}")
            print(f"NoData value for raster_restrictions: {src2.nodata}")
            print(f"Metadata for raster_restrictions: {src2.meta}")

        # Ensure both rasters have the same shape
        if raster1.shape != raster2.shape:
            raise ValueError(
                f"Rasters have different dimensions: {raster1.shape} vs {raster2.shape}"
            )

        # Create result raster with the classification logic
        result_raster = np.where(
            (raster1 == nodata1) | (raster2 == nodata2),
            nodata1,
            np.where(raster1 == raster2, 2, 1),
        )

        encoded_values = np.where(
            (raster1 == nodata1) | (raster2 == nodata2),
            nodata1,  # If either raster is nodata → assign nodata
            raster1 * 10 + raster2,  # Example: 12 means r1=1, r2=2
        )

        # Copy metadata from one raster
        out_meta = src1.meta.copy()
        out_meta.update(
            {"dtype": "uint8", "nodata": src1.nodata}
        )  # Ensure proper datatype

        # Save the result raster with match values
        with rio.open(save_fn_match, "w", **out_meta) as dest:
            dest.write(result_raster.astype(np.uint8), 1)
        with rio.open(save_fn_comparison, "w", **out_meta) as dest:
            dest.write(encoded_values.astype(np.uint8), 1)

        # save comparison differences as table
        # Flatten arrays
        flat_r1 = raster1.flatten()
        flat_r2 = raster2.flatten()
        # Filter out NoData and (0, 0) values
        valid_mask = (
            (flat_r1 != nodata1)
            & (flat_r2 != nodata2)
            & ~((flat_r1 == 0) & (flat_r2 == 0))
        )
        # Count unique value combinations
        unique_pairs = Counter(zip(flat_r1[valid_mask], flat_r2[valid_mask]))

        # Convert to DataFrame for easier analysis
        df = pd.DataFrame(list(unique_pairs.items()), columns=["Value Pair", "Count"])
        df[["Raster_Survey_Value", "Raster_Restriction_Value"]] = pd.DataFrame(
            df["Value Pair"].tolist(), index=df.index
        )
        df = df.drop(columns=["Value Pair"])  # Remove tuple column

        # **Remove remaining NaN values**
        df = df.dropna()  # Drops rows with NaN
        df = df.astype(
            {"Raster_Survey_Value": int, "Raster_Restriction_Value": int}
        )  # Convert back to int

        # **Remove rows where restriction value is 0**
        df = df[df["Raster_Restriction_Value"] != 0]
        df.reset_index(inplace=True, drop=True)
        print(df)

        df.to_csv(
            f"{self.main.outpaths['excel']}{self.main.short}_{energy}_comparison_difference_survey_restriction.csv",
            index=False,
        )
