# modules/negotiation.py

from pathlib import Path
import geopandas as gpd
import rasterio as rio
import numpy as np
import pandas as pd
from shapely.geometry import mapping
from rasterio.mask import mask
from collections import Counter
from typing import Dict, TYPE_CHECKING, Literal, Optional

if TYPE_CHECKING:
    from main import Main

# import custom utility functions
from core.utils import (
    validate_inputs,
)

from config import scenarios
from config.paths import GeoVectorFormat

from pipeline import pipeline_step


class Negotiation:
    def __init__(self, main: "Main"):
        self.main = main

    @pipeline_step(
        output=lambda self, **kw: self.main.paths.shape_restriction_numerical_out(
            energy=kw.get("energy"),
            how=kw.get("how"),
            scenario=kw.get("scenario"),
            file_format=kw.get("save_format", "shp"),
        ),
        deps=["res.merge_full_restriction_map"],
    )
    def prepare_shape_restriction_numerical(
        self,
        energy: str,
        how: Literal["100", "1"],
        scenario: Optional[str] = None,
        save_format: GeoVectorFormat = "shp",
        save: bool = False,
    ) -> Path:
        """Convert restriction shapefile status categories to numerical values.

        Pipeline step that reads a merged restriction shapefile and maps categorical
        status values (exc, res, free) to numerical codes for subsequent rasterization
        or numerical analysis. Supports two encoding schemes:
        "100" scale (100/200/300), or "1" scale (1/2/3).

        Parameters
        ----------
        energy : str
            Energy type identifier ("wind" or "pv") specifying which energy-specific
            restriction map to process. Must be a valid energy type from self.main.energy
        how : Literal["100", "1"]
            Numerical encoding scheme to apply.
            "100" maps to {exc: 100, res: 200, free: 300}
            "1" maps to {exc: 1, res: 2, free: 3}.
        scenario : Optional[str], optional
            Scenario identifier for alternative restriction configurations. If provided,
            uses scenario-specific restriction maps. Must be a valid scenario from
            config.scenarios. If None, uses default restrictions, by default None
        save : bool, optional
            Whether to save the numerically encoded shapefile to disk using the ESRI
            Shapefile driver. Output path is determined by
            self.main.paths.shape_restriction_numerical_out(), by default False

        Returns
        -------
        Path
            Absolute file path where the numerically encoded restriction shapefile is
            (or would be) saved
        """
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
        if scenario:
            validate_inputs(
                scenario,
                scenarios,
                "scenario",
            )

        save_fn = self.main.paths.shape_restriction_numerical_out(
            energy,
            how,
            scenario,
            file_format=save_format,
        )
        # create file paths
        shp_path = self.main.paths.restrictions_out(
            energy,
            "merged",
            "merged",
            scenario,
            file_format=save_format,
        )
        # read shapefile
        shp = gpd.read_file(self.main.paths.resolve_existing_vector_path(shp_path))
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
            shp.to_file(
                save_fn,
                driver=self.main.paths.vector_driver(save_format),
                mode="w",
            )

        return save_fn

    @pipeline_step(
        output=lambda self, **kw: self.main.paths.rasterized_restriction_out(
            energy=kw.get("energy"),
            how=kw.get("how"),
            scenario=kw.get("scenario"),
        ),
        deps=[
            "prepare_shape_restriction_numerical",
            {
                "name": "raster.raster_mean",
                "args": {"group": "landscapes"},
            },
        ],
    )
    def rasterize_shape_restrictions(
        self,
        energy: str,
        how: str,
        scenario: Optional[str] = None,
        save_format: GeoVectorFormat = "shp",
        save: bool = False,
    ) -> Path:
        """Convert numerically encoded restriction shapefile to raster format.

        Pipeline step that rasterizes the numerical restriction shapefile (created by
        prepare_shape_restriction_numerical) into a regular grid raster. Uses the survey
        raster as a template to ensure perfect pixel alignment for subsequent comparison.
        The "status" attribute containing numerical restriction codes is burned into the
        raster cells matching the survey grid exactly.

        Parameters
        ----------
        energy : str
            Energy type identifier ("wind" or "pv") specifying which energy-specific
            numerical restriction shapefile to rasterize. Must be a valid energy type
            from self.main.energy
        how : str
            Numerical encoding scheme identifier ("100" or "1") matching the encoding
            used in prepare_shape_restriction_numerical. Determines which numerical
            shapefile to read as input
        scenario : Optional[str], optional
            Scenario identifier for alternative restriction configurations. If provided,
            rasterizes scenario-specific numerical restrictions. Must be a valid scenario
            from config.scenarios. If None, uses default restrictions, by default None
        save : bool, optional
            Whether to save the rasterized restriction map to disk as a GeoTIFF. Output
            path is determined by self.main.paths.rasterized_restriction_out(). Creates
            a raster matching the survey raster grid exactly, by default False

        Returns
        -------
        Path
            Absolute file path where the rasterized restriction map is saved
        """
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
        if scenario:
            validate_inputs(
                scenario,
                scenarios,
                "scenario",
            )
        # create file paths
        save_fn = self.main.paths.rasterized_restriction_out(energy, how, scenario)

        # Read survey raster as template to ensure perfect grid alignment
        survey_raster_path = self.main.paths.raster_mean_out(energy)
        with rio.open(survey_raster_path) as src_template:
            template_meta = src_template.meta.copy()
            template_transform = src_template.transform
            template_shape = src_template.shape

        # Read shapefile
        shp_path = self.main.paths.shape_restriction_numerical_out(
            energy,
            how,
            scenario,
            file_format=save_format,
        )
        shp = gpd.read_file(self.main.paths.resolve_existing_vector_path(shp_path))

        # Ensure shapefile is in same CRS as template
        if shp.crs != template_meta["crs"]:
            shp = shp.to_crs(template_meta["crs"])

        # Rasterize using template grid
        from rasterio import features

        raster_array = features.rasterize(
            ((geom, value) for geom, value in zip(shp.geometry, shp["status"])),
            out_shape=template_shape,
            transform=template_transform,
            fill=0,  # nodata value
            dtype=rio.uint8,
            all_touched=True,
        )

        # # Convert to binary mask for the restriction zones (non-zero = valid)
        # mask = (raster_array > 0).astype(bool)

        # # Apply closing with a small structuring element (3x3)
        # struct = np.ones((3, 3), dtype=bool)
        # closed_mask = binary_closing(mask, structure=struct, iterations=1)

        # # Reassign values only where closed mask is True
        # raster_array = np.where(closed_mask, raster_array, 0).astype(rio.uint8)

        # Update metadata
        out_meta = template_meta.copy()
        out_meta.update(
            {
                "dtype": "uint8",
                "nodata": 0,
                "count": 1,
            }
        )

        if save:
            with rio.open(save_fn, "w", **out_meta) as dest:
                dest.write(raster_array, 1)

        return save_fn

    def _agreement_output(
        self,
        energy: str,
        scenario: Optional[str] = None,
        res_to_create: Optional[str] = None,
        save_format: GeoVectorFormat = "shp",
        **kwargs,
    ) -> Path:
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        if scenario:
            validate_inputs(
                scenario,
                scenarios,
                "scenario",
            )
        if res_to_create:
            validate_inputs(
                res_to_create,
                self.main.ls.key_list_restrictions,
                "res_to_create",
            )
        save_fn = self.main.paths.agreement_out(energy, res_to_create, scenario)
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
        scenario: Optional[str] = None,
        res_to_create: Optional[str] = None,
        save_format: GeoVectorFormat = "shp",
        save: bool = False,
    ) -> Path:
        """Compute agreement map combining survey preferences with restriction zones.

        Pipeline step that creates an agreement/suitability raster by combining landscape
        survey data (respondent preferences) with regulatory restriction zones. Supports
        two modes: (1) whole-AOI agreement by adding survey and restriction rasters
        pixel-wise, or (2) restriction-specific agreement by clipping the survey raster
        to a specific restriction zone shape. The combined output identifies areas where
        public landscape preferences align or conflict with regulatory restrictions for
        renewable energy development.

        Parameters
        ----------
        energy : str
            Energy type identifier ("wind" or "pv") specifying which energy-specific
            survey and restriction data to combine. Must be a valid energy type from
            self.main.energy
        scenario : Optional[str], optional
            Scenario identifier for alternative restriction configurations. If provided,
            uses scenario-specific restrictions in the agreement calculation. Must be a
            valid scenario from config.scenarios. If None, uses default restrictions,
            by default None
        res_to_create : Optional[str], optional
            Restriction type identifier ("exc", "res", or "free") to generate
            agreement for a specific restriction zone only. If provided, clips the survey
            raster by the specified restriction shapefile. If None, generates merged
            agreement across the entire AOI by adding survey and restriction rasters,
            by default None
        save : bool, optional
            Whether to save the agreement raster to disk as a GeoTIFF. Output path is
            determined by self.main.paths.agreement_out(). For whole-AOI mode, creates
            a combined raster with dtype uint16. For restriction-specific mode, creates
            a clipped raster preserving survey values, by default False

        Returns
        -------
        Path
            Absolute file path where the agreement raster is (or would be) saved
        """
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
        if scenario:
            validate_inputs(
                scenario,
                scenarios,
                "scenario",
            )

        save_fn = self.main.paths.agreement_out(energy, res_to_create, scenario)

        if res_to_create:
            # agreement for a single restriction (clip the mean raster by shape)
            raster_path = self.main.paths.raster_mean_out(energy)
            shape_path = self.main.paths.restrictions_out(
                energy,
                res_to_create,
                "overlay",
                scenario,
                file_format=save_format,
            )

            shp = gpd.read_file(
                self.main.paths.resolve_existing_vector_path(shape_path)
            )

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
            raster_survey_path = self.main.paths.raster_mean_out(energy)
            raster_restriction_path = self.main.paths.rasterized_restriction_out(
                energy, "100", scenario
            )

            with (
                rio.open(raster_survey_path) as src1,
                rio.open(raster_restriction_path) as src2,
            ):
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
        output=lambda self, **kw: self.main.paths.raster_classified_out(
            energy=kw.get("energy"),
            scenario=kw.get("scenario"),
        ),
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
        scenario: Optional[str] = None,
        save: bool = False,
    ) -> Path:
        """Classify continuous survey preference raster into discrete categories.

        Pipeline step that discretizes the continuous landscape survey preference raster
        (values 0-100) into three ordinal classes representing low, medium, and high
        landscape quality preferences. Uses threshold bins at 33.33 and 66.66 to create
        equal-width intervals. The classified raster simplifies comparison with categorical
        restriction data and enables contingency analysis of preference-restriction
        alignment for renewable energy siting.

        Parameters
        ----------
        energy : str
            Energy type identifier ("wind" or "pv") specifying which energy-specific
            survey preference raster to classify. Must be a valid energy type from
            self.main.energy
        scenario : Optional[str], optional
            Scenario identifier for alternative configurations. Currently not used in
            this method but included for consistency with other pipeline steps. If
            provided, must be a valid scenario from config.scenarios, by default None
        save : bool, optional
            Whether to save the classified survey raster to disk as a GeoTIFF. Output
            path is determined by self.main.paths.raster_classified_out(). Creates a
            uint8 raster with values 1 (low), 2 (medium), 3 (high), and 0 (nodata),
            by default False

        Returns
        -------
        Path
            Absolute file path where the classified survey raster is (or would be) saved
        """
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        if scenario:
            validate_inputs(
                scenario,
                scenarios,
                "scenario",
            )

        save_fn = self.main.paths.raster_classified_out(energy, scenario)

        raster_path = self.main.paths.raster_mean_out(energy)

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
            "match": lambda self, **kw: self.main.paths.comparison_match_simple_out(
                energy=kw.get("energy"),
                scenario=kw.get("scenario"),
            ),
            "comparison_full": lambda self, **kw: self.main.paths.comparison_out_full(
                energy=kw.get("energy"),
                scenario=kw.get("scenario"),
            ),
            "comparison_out_match": lambda self, **kw: self.main.paths.comparison_out_match(
                energy=kw.get("energy"),
                scenario=kw.get("scenario"),
            ),
            "comparison_out_nomatch": lambda self, **kw: self.main.paths.comparison_out_nomatch(
                energy=kw.get("energy"),
                scenario=kw.get("scenario"),
            ),
            "csv": lambda self, **kw: self.main.paths.comparison_csv_out(
                energy=kw.get("energy"),
                scenario=kw.get("scenario"),
            ),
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
        scenario: Optional[str] = None,
        save: bool = False,
    ) -> Dict[str, Path]:
        """Compare classified survey and restriction rasters for agreement analysis.

        Pipeline step that performs pixel-wise comparison between the classified survey
        preference raster (1=low, 2=medium, 3=high) and the numerical restriction raster
        (1=exc, 2=res, 3=free). Generates three outputs: (a) match raster indicating where
        values agree (2) or disagree (1), (b) encoded comparison raster combining both
        values as restriction*10 + survey for detailed contingency analysis, and (c) CSV
        summary table with pairwise value counts. Used to quantify alignment between
        public landscape preferences and regulatory restrictions for renewable energy siting.

        Parameters
        ----------
        energy : str
            Energy type identifier ("wind" or "pv") specifying which energy-specific
            classified survey and restriction rasters to compare. Must be a valid energy
            type from self.main.energy
        scenario : Optional[str], optional
            Scenario identifier for alternative restriction configurations. If provided,
            uses scenario-specific restrictions in the comparison. Must be a valid scenario
            from config.scenarios. If None, uses default restrictions, by default None
        save : bool, optional
            Whether to save the comparison outputs to disk. Creates three files: match
            raster (uint8, values 0/1/2), comparison raster (uint8, encoded pairs), and
            CSV summary table with pairwise value counts. Paths determined by
            self.main.paths.comparison_*_out() methods, by default False

        Returns
        -------
        Dict[str, Path]
            Dictionary with three keys mapping output types to file paths:
            - "match": Path to match raster (1=disagree, 2=agree, 0=nodata)
            - "comparison": Path to encoded comparison raster (restriction*10 + survey)
            - "csv": Path to CSV summary table with Restriction_Value, Survey_Value, Count columns

        Raises
        ------
        ValueError
            If the two input rasters have different dimensions (shape mismatch), preventing
            pixel-wise comparison. Both rasters must have identical rows and columns
        """
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        if scenario:
            validate_inputs(
                scenario,
                scenarios,
                "scenario",
            )
        results = {}
        # output files
        save_fn_match = self.main.paths.comparison_match_simple_out(energy, scenario)
        results["match"] = save_fn_match
        save_fn_comparison_full = self.main.paths.comparison_out_full(energy, scenario)
        results["comparison"] = save_fn_comparison_full
        save_fn_comparison_match = self.main.paths.comparison_out_match(
            energy, scenario
        )
        results["comparison_match"] = save_fn_comparison_match
        save_fn_comparison_nomatch = self.main.paths.comparison_out_nomatch(
            energy, scenario
        )
        results["comparison_nomatch"] = save_fn_comparison_nomatch
        csv_fn = self.main.paths.comparison_csv_out(energy, scenario)
        results["csv"] = csv_fn

        # required source rasters
        raster_restrictions_path = self.main.paths.rasterized_restriction_out(
            energy, "1", scenario
        )
        raster_survey_path = self.main.paths.raster_classified_out(energy, scenario)

        # read rasters (now perfectly aligned since restriction raster uses survey as template)
        with rio.open(raster_restrictions_path) as src_restr:
            raster1 = src_restr.read(1)
            out_meta = src_restr.meta.copy()
            nodata1 = src_restr.nodata if src_restr.nodata is not None else 0

        with rio.open(raster_survey_path) as src_survey:
            raster2 = src_survey.read(1)
            nodata2 = src_survey.nodata if src_survey.nodata is not None else 0

        # handle NaN or non-integer nodata values
        if np.isnan(nodata1) if isinstance(nodata1, float) else False:
            nodata1 = 0
        if np.isnan(nodata2) if isinstance(nodata2, float) else False:
            nodata2 = 0

        # convert to int for uint8 compatibility
        nodata1_int = int(nodata1) if not np.isnan(nodata1) else 0
        nodata2_int = int(nodata2) if not np.isnan(nodata2) else 0

        # replace NaNs with nodata
        raster1 = np.where(np.isnan(raster1), nodata1_int, raster1).astype(np.uint8)
        raster2 = np.where(np.isnan(raster2), nodata2_int, raster2)

        # update metadata for output
        out_meta.update({"dtype": "uint8", "nodata": nodata1_int})

        # shape check
        if raster1.shape != raster2.shape:
            raise ValueError(
                f"Rasters have different dimensions: {raster1.shape} vs {raster2.shape}"
            )

        # compute outputs
        match_raster = np.where(
            (raster1 == nodata1_int) | (raster2 == nodata2_int),
            nodata1_int,
            np.where(raster1 == raster2, 2, 1),
        ).astype(np.uint8)

        comparison_raster_full = np.where(
            (raster1 == nodata1_int) | (raster2 == nodata2_int),
            nodata1_int,
            (raster1 * 10 + raster2),
        ).astype(np.uint8)

        # Create derived masks for match/nomatch outputs
        mask_match = (
            (comparison_raster_full >= 11)
            & (comparison_raster_full <= 99)
            & ((comparison_raster_full // 10) == (comparison_raster_full % 10))
        )
        comparison_raster_match = np.where(mask_match, comparison_raster_full, np.nan)

        mask_nomatch = ~mask_match
        comparison_raster_nomatch = np.where(
            mask_nomatch, comparison_raster_full, np.nan
        )

        # save rasters if requested
        if save:
            with rio.open(save_fn_match, "w", **out_meta) as dest:
                dest.write(match_raster, 1)

            with rio.open(save_fn_comparison_full, "w", **out_meta) as dest:
                dest.write(comparison_raster_full, 1)

            with rio.open(save_fn_comparison_match, "w", **out_meta) as dest:
                dest.write(comparison_raster_match, 1)

            with rio.open(save_fn_comparison_nomatch, "w", **out_meta) as dest:
                dest.write(comparison_raster_nomatch, 1)

        # build summary table of pairwise counts
        flat_r1 = raster1.ravel()
        flat_r2 = raster2.ravel()
        valid_mask = (
            (flat_r1 != nodata1_int)
            & (flat_r2 != nodata2_int)
            & ~((flat_r1 == 0) & (flat_r2 == 0))
        )
        pairs = Counter(zip(flat_r1[valid_mask], flat_r2[valid_mask]))

        summary_df = pd.DataFrame(list(pairs.items()), columns=["Value Pair", "Count"])
        if not summary_df.empty:
            summary_df[["Restriction_Value", "Survey_Value"]] = pd.DataFrame(
                summary_df["Value Pair"].tolist(), index=summary_df.index
            )
            summary_df = summary_df.drop(columns=["Value Pair"])
            summary_df = summary_df.dropna()
            # convert to int where possible
            summary_df = summary_df.astype(
                {"Restriction_Value": int, "Survey_Value": int}
            )
            summary_df = summary_df[summary_df["Restriction_Value"] != 0].reset_index(
                drop=True
            )
            summary_df.sort_values(
                by=["Restriction_Value", "Survey_Value"], inplace=True
            )
        else:
            summary_df = pd.DataFrame(
                columns=["Restriction_Value", "Survey_Value", "Count"]
            )
        print(summary_df)
        if save:
            summary_df.to_csv(csv_fn, index=False)

        return results
