# modules/landscape_services.py

import os
from pathlib import Path
import geopandas as gpd
import pandas as pd
import numpy as np

from typing import Dict, List, TYPE_CHECKING, Optional, Union

if TYPE_CHECKING:
    from main import Main

# import custom utility functions
from core.utils import (
    quick_plot,
    validate_inputs,
)

from config import scenarios
from config.paths import GeoVectorFormat

from pipeline import pipeline_step


class LandscapeServices:
    def __init__(self, main: "Main"):
        self.main = main

        # Load the data once in the constructor
        self.lq_df = self.read_xlsx(self.main.paths._lq_table)
        self.fill_columns()  # fills empty rows with the previous row's values

        self.valid_ls_survey = [
            x for x in self.valid_ls if x not in ["MIL", "TEX"]
        ]  # list where 'MIL' and 'TEX' are removed for the survey data

        # Initialize dicts once
        self.cc_dict = self._get_color_codes()
        self.lq_names_dict = self._create_lq_names_dict()
        self.ls_names_dict = self._create_ls_names_dict()
        self.ac_names_dict = self._create_ac_names_dict()

        # Initialize shape files list once
        self.shapes_list: List[Path] = list(self.main.paths._shapes.glob("*.shp"))

        # Create the LQ dictionary once
        self.lq_dict = self._create_lq_dict()

        self.area_codes_restriction = self.get_area_codes_restriction(scenario=None)
        self.key_list_restrictions = [
            *self.area_codes_restriction[self.main.energy[0]].keys()
        ]

    @property
    def valid_ls(self):
        return self.lq_df["LS_TEXT"].unique().tolist()

    @property
    def valid_lq(self):
        return self.lq_df["LQ_TEXT"].unique().tolist()

    @property
    def valid_ac(self):
        return self.lq_df["AREA_CODE"].unique().tolist()

    def read_xlsx(self, fp) -> pd.DataFrame:
        """Read landscape quality (LQ) table from Excel file.

        Loads an Excel spreadsheet containing landscape service and quality definitions,
        reading columns A through P with the first row as header. Used to import the
        structured LQ reference tables that define landscape characteristics, area codes,
        and restriction mappings.

        Parameters
        ----------
        fp : Path or str
            File path to the Excel file (.xlsx) containing the LQ table

        Returns
        -------
        pd.DataFrame
            DataFrame with landscape quality data including columns for landscape services
            (LS_TEXT), landscape qualities (LQ_TEXT), area codes (AREA_CODE), and
            restriction categories
        """
        df = pd.read_excel(fp, header=0, usecols="A:P")
        return df

    def fill_columns(
        self,
        mindex: bool = False,
        printer: bool = False,
    ) -> None:
        """Forward-fill empty cells in the first six columns of the LQ DataFrame.

        Normalizes empty and whitespace-only strings to NaN, then propagates the last
        valid value downward to fill gaps in the first six columns. This ensures that
        hierarchical/grouped rows inherit values from their parent categories. Optionally
        sets a multiindex on the filled columns for better DataFrame organization.

        Parameters
        ----------
        mindex : bool, optional
            Whether to set the first six columns as a MultiIndex on the DataFrame after
            filling. Useful for hierarchical viewing but not required for processing,
            by default False
        printer : bool, optional
            Whether to print the first 10 rows of the filled columns for diagnostic
            purposes, by default False
        """
        # Choose the first six columns
        cols = self.lq_df.columns[:6].tolist()

        # Normalize empty/whitespace-only strings to NaN so ffill works reliably
        self.lq_df[cols] = self.lq_df[cols].replace(r"^\s*$", np.nan, regex=True)

        # Forward-fill downwards and assign back
        self.lq_df[cols] = self.lq_df[cols].ffill(axis=0)

        if printer:
            print(self.lq_df[cols].head(10))

        # optional setting of a multiindex for the dataframe (is not necessary as of now for the next steps, can be used for a better overview of the table)
        if mindex:
            self.lq_df = self.lq_df.set_index(cols)

    def get_area_codes_restriction(
        self,
        scenario: Optional[str] = None,
        printer: bool = False,
    ) -> Dict[str, Dict[str, List[int]]]:
        """Extract area codes grouped by energy type and restriction category.

        Loads the appropriate LQ table (default or scenario-specific) and extracts area
        codes for each restriction type (exc, res, free, texc) per energy type. Identifies
        restriction columns by energy type prefix and parses restriction types from column
        suffixes. Used to map which landscape areas fall under different restriction levels
        for renewable energy planning.

        Parameters
        ----------
        scenario : Optional[str], optional
            Scenario identifier to load scenario-specific restriction mappings. If None,
            uses the default LQ table. Must be a valid scenario from config.scenarios,
            by default None
        printer : bool, optional
            Whether to print the extracted area codes dictionary for diagnostic purposes,
            by default False

        Returns
        -------
        Dict[str, Dict[str, List[int]]]
            Nested dictionary with structure {energy_type: {restriction_type: [area_codes]}}.
            For example: {"wind": {"exc": [1110, 1112], "res": [2234], "free": [3314, 3325]},
            "pv": {"exc": [1114], "res": [2012, 2013], "free": [3012]}}
        """
        validate_inputs(
            scenario,
            scenarios,
            "scenario",
        )
        if scenario:
            fp = self.main.paths._scenario_table(scenario)
            # reload the DataFrame to use correct table source
            self.lq_df = self.read_xlsx(fp)
        elif scenario is None:
            # Always reload the default file to avoid using a possibly modified scenario as source
            fp = self.main.paths._lq_table
            self.lq_df = self.read_xlsx(fp)
        area_code_columns = [
            x for x in self.lq_df.columns if x.startswith(tuple(self.main.energy))
        ]

        area_codes = {
            e: {
                col.split("_")[-1]: self.lq_df[self.lq_df[col].notnull()]["AREA_CODE"]  # type: ignore
                .unique()
                .tolist()
                for col in area_code_columns
                if e in col
            }
            for e in self.main.energy
        }

        if printer:
            print(f"Area codes for region {self.main.region}:\n\n{area_codes}\n")

        return area_codes

    def _create_lq_names_dict(
        self,
        printer: bool = False,
    ) -> Dict[str, str]:
        """Create mapping dictionary from LQ codes to their German full names.

        Extracts the German descriptive names for all landscape quality (LQ) codes from
        the "Landschaftsqualitäten" column in the LQ DataFrame. Used for generating
        human-readable labels in maps, reports, and visualizations where LQ abbreviations
        need to be expanded to their full German names.

        Parameters
        ----------
        printer : bool, optional
            Whether to print the extracted LQ names dictionary for diagnostic purposes,
            by default False

        Returns
        -------
        Dict[str, str]
            Dictionary mapping LQ codes to German names. For example:
            {"ALQ": "Ästhetische Landschaftsqualität", ...}
        """
        lq_names_dict = {}
        for lq in self.valid_lq:
            name = self.lq_df.loc[
                self.lq_df["LQ_TEXT"] == lq, "Landschaftsqualitäten"
            ].iloc[  # type: ignore
                0
            ]  # type: ignore
            lq_names_dict[lq] = name

        if printer:
            print(
                f"Names for LQ from Table for region {self.main.region}: \n{lq_names_dict}\n"
            )

        return lq_names_dict

    def _create_ls_names_dict(
        self,
        printer: bool = False,
    ) -> Dict[str, str]:
        """Create mapping dictionary from LS codes to their German full names.

        Extracts the German descriptive names for all landscape service (LS) codes from
        the "Landschaftsleistung" column in the LQ DataFrame. Used for generating
        human-readable labels in maps, reports, and visualizations where LS abbreviations
        need to be expanded to their full German names.

        Parameters
        ----------
        printer : bool, optional
            Whether to print the extracted LS names dictionary for diagnostic purposes,
            by default False

        Returns
        -------
        Dict[str, str]
            Dictionary mapping LS codes to German names. For example:
            {"AGR": "Agrarlandschaft", "FOR": "Forstlandschaft", ...}
        """
        ls_names_dict = {}
        for ls in self.valid_ls:
            name = self.lq_df.loc[
                self.lq_df["LS_TEXT"] == ls, "Landschaftsleistung"
            ].iloc[  # type: ignore
                0
            ]  # type: ignore
            ls_names_dict[ls] = name

        if printer:
            print(
                f"Names for LS from Table for region {self.main.region}: \n{ls_names_dict}\n"
            )

        return ls_names_dict

    def _create_ac_names_dict(
        self,
        printer: bool = False,
    ) -> Dict[str, str]:
        """Create mapping dictionary from area codes to their descriptive text names.

        Extracts the descriptive text names for all area codes (AC) from the "AREA_TEXT"
        column in the LQ DataFrame. Area codes represent specific landscape classifications
        or zones within the study region. Used for generating human-readable labels in
        maps, reports, and visualizations where numeric area codes need to be expanded
        to their descriptive names.

        Parameters
        ----------
        printer : bool, optional
            Whether to print the extracted area code names dictionary for diagnostic
            purposes, by default False

        Returns
        -------
        Dict[str, str]
            Dictionary mapping area codes to their text descriptions. For example:
            {1110: "Wald", 2234: "Acker", 3314: "Siedlung", ...}
        """
        ac_names_dict = {}
        for ac in self.valid_ac:
            name = self.lq_df.loc[self.lq_df["AREA_CODE"] == ac, "AREA_TEXT"].iloc[0]  # type: ignore
            ac_names_dict[ac] = name

        if printer:
            print(
                f"Names for AC from Table for region {self.main.region}: \n{ac_names_dict}\n"
            )

        return ac_names_dict

    def _get_color_codes(
        self,
        printer: bool = False,
    ) -> Dict[int, str]:
        """Extract color codes for area codes from the LQ DataFrame.

        Retrieves the color codes associated with each area code from the "COLOR_CODE"
        column in the LQ DataFrame. Color codes are typically used for consistent
        visualization styling across maps and plots, ensuring each area type is displayed
        with its designated color scheme. Creates a mapping dictionary for quick color
        lookup during rendering operations.

        Parameters
        ----------
        printer : bool, optional
            Whether to print the extracted color codes dictionary for diagnostic purposes,
            by default False

        Returns
        -------
        Dict[int, str]
            Dictionary mapping area codes to their color code strings. For example:
            {1110: "#228B22", 2234: "#FFD700", 3314: "#CD853F", ...}
        """
        color_codes_list = self.lq_df["COLOR_CODE"].astype(str).tolist()

        color_dict = {
            ac: cc
            for ac in self.valid_ac
            for cc in color_codes_list
            if cc
            in self.lq_df.loc[
                self.lq_df["AREA_CODE"] == ac, "COLOR_CODE"
            ].tolist()  # type: ignore
        }

        if printer:
            print(
                f"Extracted color codes from Table for region {self.main.region}: \n{color_dict}\n"
            )

        return color_dict

    def _create_lq_dict(
        self,
        printer: bool = False,
        include_scenario_distance_files: bool = False,
    ) -> Dict[str, Dict[str, Dict[int, Path]]]:
        """Build hierarchical dictionary mapping LQ → LS → Area Code → Shapefile paths.

        Creates a three-level nested dictionary structure that organizes shapefile paths
        by their landscape quality (LQ), landscape service (LS), and area code (AC)
        classifications. This hierarchical organization enables efficient lookup and
        processing of shapefiles based on their landscape characteristics. Used throughout
        the module to systematically generate and aggregate landscape service and quality
        shapefiles.

        Parameters
        ----------
        printer : bool, optional
            Whether to print the complete LQ dictionary structure for diagnostic purposes,
            by default False

        Returns
        -------
        Dict[str, Dict[str, Dict[int, Path]]]
            Three-level nested dictionary with structure {LQ: {LS: {AC: shapefile_path}}}.
            For example: {"ALQ": {"RTL": {1110: Path("...1110.shp"), 1112: Path("...1112.shp")},
            "AGR": {2234: Path("...2234.shp")}}, ...}
        """
        standard_distance_files = {
            name.lower() for name in self.main.paths.get_standard_distance_files() or []
        }
        scenario_distance_files = {
            name.lower() for name in self.main.paths.get_region_distance_files() or []
        }

        def select_shape_for_ac(ac: int) -> Optional[Path]:
            matching_shapes = [shp for shp in self.shapes_list if str(ac) in shp.name]
            if not matching_shapes:
                return None

            for shp in matching_shapes:
                if shp.name.lower() in standard_distance_files:
                    return shp

            if include_scenario_distance_files:
                for shp in matching_shapes:
                    if shp.name.lower() in scenario_distance_files:
                        return shp

            for shp in matching_shapes:
                if shp.name.lower() not in scenario_distance_files:
                    return shp

            return matching_shapes[0]

        lq_dict: Dict[str, Dict[str, Dict[int, Path]]] = {}
        for lq in self.valid_lq:
            lq_dict[lq] = {}
            valid_ls_for_lq = (
                self.lq_df.loc[self.lq_df["LQ_TEXT"] == lq, "LS_TEXT"].unique().tolist()  # type: ignore
            )
            for ls in self.valid_ls:
                if ls not in valid_ls_for_lq:
                    continue

                valid_ac_for_ls = (
                    self.lq_df.loc[self.lq_df["LS_TEXT"] == ls, "AREA_CODE"]
                    .unique()  # type: ignore
                    .tolist()
                )
                ac_dict: Dict[int, Path] = {}
                for ac in self.valid_ac:
                    if ac not in valid_ac_for_ls:
                        continue

                    shp = select_shape_for_ac(ac)
                    if shp is not None:
                        ac_dict[ac] = shp

                lq_dict[lq][ls] = ac_dict

        if printer:
            print(f"LQ Dictionary for region {self.main.region}:\n{lq_dict}\n")

        return lq_dict

    def _create_ls_output(
        self,
        ls_to_create: Optional[Union[str, List[str]]] = None,
        save_format: GeoVectorFormat = "shp",
        **kwargs,
    ) -> Dict[str, str]:
        """Return output file paths for ls shapefiles without performing I/O operations.

        Lightweight helper method that determines the expected output file paths for shapefiles.
        Used by the pipeline system to resolve dependencies and validate outputs
        without reading or creating actual files.
        """
        if ls_to_create:
            validate_inputs(
                ls_to_create,
                self.valid_ls,
                "ls_to_create",
            )
        results = {}
        for ls_dict in self.lq_dict.values():
            for ls in ls_dict.keys():
                if ls_to_create and ls not in ls_to_create:
                    continue
                save_fn = self.main.paths.ls_out(ls, file_format=save_format)
                results[ls] = save_fn
        return results

    @pipeline_step(
        output=lambda self, **kw: self._create_ls_output(**kw),
    )
    def create_ls(
        self,
        ls_to_create: Optional[Union[str, List[str]]] = None,
        save_format: GeoVectorFormat = "shp",
        save: bool = False,
        plotter: bool = False,
    ) -> Dict[str, str]:
        """Aggregate area code shapefiles into landscape service (LS) shapefiles.

        Pipeline step that concatenates all area code shapefiles belonging to each
        landscape service (LS) category into unified LS shapefiles. Reads shapefiles
        from the hierarchical lq_dict structure, reprojects them to the project CRS,
        concatenates geometries, and optionally saves the aggregated results. This is
        the first aggregation level in the landscape processing pipeline, grouping
        detailed area codes into broader service categories.

        Parameters
        ----------
        ls_to_create : Optional[Union[str, List[str]]], optional
            LS code(s) to process. If provided, only the specified LS categories will
            be aggregated (e.g., "AGR", "FOR"). Must be valid LS codes from self.valid_ls.
            If None, processes all LS categories found in the lq_dict, by default None
        save : bool, optional
            Whether to save the aggregated LS shapefiles to disk using the ESRI Shapefile
            driver. Output paths are determined by self.main.paths.ls_out(), by default False
        plotter : bool, optional
            Whether to display a quick plot of each aggregated LS shapefile for visual
            verification during processing, by default False

        Returns
        -------
        Dict[str, str]
            Dictionary mapping LS codes to their output shapefile paths. Keys are LS
            code strings (e.g., "AGR", "FOR"), values are absolute file path strings
            where the shapefiles are (or would be) saved
        """
        if ls_to_create:
            validate_inputs(
                ls_to_create,
                self.valid_ls,
                "ls_to_create",
            )
        results = {}

        # diagnostic: how many LS groups and total shapes
        total_ls = sum(len(ls_dict) for ls_dict in self.lq_dict.values())
        # print a short diagnostic so long runs are visible
        if ls_to_create:
            print(f"🛠️ [create_ls]: processing selected LS groups: {ls_to_create}")
        else:
            print(f"🛠️ [create_ls]: processing {total_ls} LS groups")

        for ls_dict in self.lq_dict.values():
            for ls, shape_dict in ls_dict.items():
                if ls_to_create and ls not in ls_to_create:
                    continue
                save_fn = self.main.paths.ls_out(ls, file_format=save_format)

                files = list(shape_dict.values())
                if not files:
                    # nothing to concat for this ls
                    continue

                # diagnostic: sample of files to be read
                sample = files[:5]
                print(f"🛠️ [create_ls]: '{ls}' -> {len(files)} files, sample: {sample}")

                frames = []
                for fp in files:
                    if not fp or not os.path.exists(fp):
                        print(f"🛠️ [create_ls]: skipping missing path: {fp}")
                        continue
                    try:
                        g = gpd.read_file(fp).to_crs(self.main.crs)
                    except Exception as e:
                        print(f"🛠️ [create_ls]: failed to read '{fp}': {e}")
                        continue
                    frames.append(g)

                if not frames:
                    print(f"🛠️ [create_ls]: no valid frames for '{ls}', skipping")
                    continue

                # concatenate safely
                shp = pd.concat(frames, ignore_index=True)
                shp = gpd.GeoDataFrame(shp, geometry="geometry", crs=self.main.crs)
                shp = shp.drop(columns=["Shape_Area", "Shape_Leng"], errors="ignore")

                title = f"{ls} in {self.main.region}"
                if plotter:
                    quick_plot("shape", shp, title)
                if save:
                    self.main.paths.save_vector(shp, save_fn, file_format=save_format)
                results[ls] = save_fn

        return results

    def _create_lq_output(
        self,
        lq_to_create: Optional[Union[str, List[str]]] = None,
        save_format: GeoVectorFormat = "shp",
        **kwargs,
    ) -> Dict[str, str]:
        """Return output file paths for ls shapefiles without performing I/O operations.

        Lightweight helper method that determines the expected output file paths for shapefiles.
        Used by the pipeline system to resolve dependencies and validate outputs
        without reading or creating actual files.
        """
        if lq_to_create:
            validate_inputs(
                lq_to_create,
                self.valid_lq,
                "lq_to_create",
            )
        results = {}
        for lq in self.lq_dict.keys():
            if lq_to_create and lq not in lq_to_create:
                continue
            save_fn = self.main.paths.lq_out(lq, file_format=save_format)
            results[lq] = save_fn
        return results

    @pipeline_step(
        output=lambda self, **kw: self._create_lq_output(**kw),
        deps=["create_ls"],
    )
    def create_lq(
        self,
        lq_to_create: Optional[Union[str, List[str]]] = None,
        save_format: GeoVectorFormat = "shp",
        save: bool = False,
        plotter: bool = False,
    ) -> Dict[str, str]:
        """Aggregate landscape service (LS) shapefiles into landscape quality (LQ) shapefiles.

        Pipeline step that concatenates all landscape service (LS) shapefiles belonging
        to each landscape quality (LQ) category into unified LQ shapefiles. Depends on
        create_ls() to provide the LS shapefiles as input. Reads LS shapefiles from paths
        generated by the previous pipeline step, reprojects them to the project CRS,
        concatenates geometries, and optionally saves the aggregated results. This is
        the second aggregation level in the landscape processing pipeline, grouping
        landscape services into broader quality categories.

        Parameters
        ----------
        lq_to_create : Optional[Union[str, List[str]]], optional
            LQ code(s) to process. If provided, only the specified LQ categories will
            be aggregated (e.g., "ALQ", "EXC"). Must be valid LQ codes from self.valid_lq.
            If None, processes all LQ categories found in the lq_dict, by default None
        save : bool, optional
            Whether to save the aggregated LQ shapefiles to disk using the ESRI Shapefile
            driver. Output paths are determined by self.main.paths.lq_out(), by default False
        plotter : bool, optional
            Whether to display a quick plot of each aggregated LQ shapefile for visual
            verification during processing, by default False

        Returns
        -------
        Dict[str, str]
            Dictionary mapping LQ codes to their output shapefile paths. Keys are LQ
            code strings (e.g., "ALQ", "EXC"), values are absolute file path strings
            where the shapefiles are (or would be) saved
        """
        if lq_to_create:
            validate_inputs(
                lq_to_create,
                self.valid_lq,
                "lq_to_create",
            )
        results = {}
        # restructure lq_dict to have lq as top-level keys and shape paths as values
        lq_dict_paths: Dict[str, Dict[str, Path]] = {}
        for lq, ls_dict in self.lq_dict.items():
            if lq_to_create and lq not in lq_to_create:
                continue
            lq_dict_paths[lq] = {
                ls: self.main.paths.ls_out(ls, file_format=save_format)
                for ls in ls_dict.keys()
            }
        for lq, ls_dict in lq_dict_paths.items():
            if lq_to_create and lq not in lq_to_create:
                continue

            files = [fp for fp in ls_dict.values()]
            if not files:
                # nothing to concat for this lq
                continue
            sample = files[:5]
            print(f"🛠️ [create_lq]: '{lq}' -> {len(files)} files, sample: {sample}")

            frames = []
            for fp in files:
                resolved_fp = self.main.paths.resolve_existing_vector_path(fp)
                if not resolved_fp or not os.path.exists(resolved_fp):  # type: ignore
                    print(f"🛠️ [create_lq]: skipping missing path: {fp}")
                    continue
                try:
                    g = gpd.read_file(resolved_fp).to_crs(self.main.crs)  # type: ignore
                except Exception as e:
                    print(f"🛠️ [create_lq]: failed to read '{fp}': {e}")
                    continue
                frames.append(g)

            if not frames:
                print(f"🛠️ [create_lq]: no valid frames for '{lq}', skipping")
                continue

            shp = pd.concat(frames, ignore_index=True)
            shp = gpd.GeoDataFrame(shp, geometry="geometry", crs=self.main.crs)
            shp = shp.drop(columns=["Shape_Area", "Shape_Leng"], errors="ignore")

            title = f"{lq} in {self.main.region}"
            if plotter:
                quick_plot("shape", shp, title)
            save_fn = self.main.paths.lq_out(lq, file_format=save_format)
            if save:
                self.main.paths.save_vector(shp, save_fn, file_format=save_format)
            results[lq] = save_fn

        return results

    @pipeline_step(
        output=lambda self, **kw: self.main.paths.lq_full_out(
            file_format=kw.get("save_format", "shp")
        ),
        deps=["create_lq"],
    )
    def create_full_lq(
        self,
        save_format: GeoVectorFormat = "shp",
        save: bool = False,
        plotter: bool = False,
    ) -> Path:
        """Create unified shapefile combining all landscape quality (LQ) categories.

        Final aggregation pipeline step that concatenates all LQ shapefiles (excluding
        exclusion zones with "EXC" in their names) into a single comprehensive landscape
        quality shapefile covering the entire study region. Depends on create_lq() to
        provide the individual LQ shapefiles as input. Reads all non-exclusion LQ
        shapefiles, reprojects them to the project CRS, concatenates geometries, and
        optionally saves the result. This represents the complete landscape quality
        assessment for the region, used for comprehensive spatial analysis and visualization.

        Parameters
        ----------
        save : bool, optional
            Whether to save the unified full LQ shapefile to disk using the ESRI Shapefile
            driver. Output path is determined by self.main.paths.lq_full_out(), by default False
        plotter : bool, optional
            Whether to display a quick plot of the unified full LQ shapefile for visual
            verification, by default False

        Returns
        -------
        str
            Absolute file path string where the unified full LQ shapefile is (or would be)
            saved

        Raises
        ------
        ValueError
            If no LQ files are found to concatenate after filtering out exclusion zones.
            This indicates missing input files from the create_lq() pipeline step
        ValueError
            If no valid GeoDataFrame frames could be loaded from the LQ files. This occurs
            when all file reads fail due to missing files, corrupted data, or read errors
        """
        save_fn = self.main.paths.lq_full_out(file_format=save_format)
        lq_paths = {
            lq: self.main.paths.lq_out(lq, file_format=save_format)
            for lq in self.lq_dict.keys()
        }

        files = [fp for fp in lq_paths.values() if "EXC" not in fp.name]
        if not files:
            # nothing to concat
            raise ValueError("🛠️ [create_full_lq]: No files found to concatenate")
        sample = files[:5]
        print(f"🛠️ [create_full_lq]: 'FULL_LQ' -> {len(files)} files, sample: {sample}")
        frames = []
        for fp in files:
            resolved_fp = self.main.paths.resolve_existing_vector_path(fp)
            try:
                g = gpd.read_file(resolved_fp).to_crs(self.main.crs)  # type: ignore
            except Exception as e:
                print(f"🛠️ [create_full_lq]: failed to read '{fp}': {e}")
            frames.append(g)

        if not frames:
            raise ValueError("🛠️ [create_full_lq]: No valid frames found")

        shp = pd.concat(frames, ignore_index=True)
        shp = gpd.GeoDataFrame(
            shp, geometry="geometry", crs=self.main.crs
        )  # Ensure GeoDataFrame
        shp = shp.drop(columns=["Shape_Area", "Shape_Leng"], errors="ignore")
        title = f"LQ for {self.main.region}"
        if plotter:
            quick_plot("shape", shp, title)
        if save:
            self.main.paths.save_vector(shp, save_fn, file_format=save_format)

        return save_fn
