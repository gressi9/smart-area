from pathlib import Path
from typing import Any, Literal, Optional, List
from glob import glob

from .shared import PlotKind, SCENARIO_DISTANCE_OVERRIDES, STANDARD_DISTANCE_FILES

GeoVectorFormat = Literal["shp", "geojson"]

ROOT = Path("C:/SmartArea/python")


class Paths:
    ROOT = ROOT
    GIS_SOURCE = ROOT / "gis_source"
    GIS_EXPORT = ROOT / "gis_export"
    DATA_SOURCE = ROOT / "data_source"
    DATA_EXPORT = ROOT / "data_export"
    PLOTS = ROOT / "plots"

    def __init__(self, short: str):
        self.short = short

    def validate_input_files(self) -> None:
        """Validate that required input files exist before pipeline execution.

        Performs early validation of critical input files to fail fast if required
        data is missing. This prevents wasting time deep inside the pipeline by
        checking file existence upfront. Only validates input files that are expected
        to exist before any pipeline steps run; output directories are created as
        needed and are not validated here.

        The validation checks:
        - Survey data files (CSV, Excel tables)
        - Area of interest (AOI) shapefiles
        - City locations shapefile
        - Wind energy plant locations (if applicable)
        - Optional county boundaries and wind suitability zones

        Raises
        ------
        FileNotFoundError
            If any required input files are missing. The exception message lists all
            missing files with their expected paths for easy troubleshooting.

        Notes
        -----
        This method should be called once during initialization before any pipeline
        steps are executed. It checks file existence using Path.exists() for standard
        files and glob patterns for flexible matching where wildcards are used.
        """
        missing = []

        # Required input files - these must exist
        required_files = [
            ("Survey CSV", self._csv_survey_results),
            ("LQ Table", self._lq_table),
            ("AOI Shapefile", self._aoi),
            ("Cities Shapefile", self.cities),
            ("WEA Shapefile", self._wea),
        ]

        for label, path in required_files:
            if not path.exists():
                missing.append(f"{label}: {path}")

        # Optional files - check but don't fail if missing
        optional_files = [
            ("County AOI", self._aoi_county),
            ("Wind Zones", self._windzones),
        ]

        for label, path in optional_files:
            if not path.exists():
                # Just warn, don't add to missing list
                pass

        if missing:
            raise FileNotFoundError(
                "Required input files are missing. Please check your data setup:\n"
                + "\n".join(f"  - {item}" for item in missing)
            )

    def _ensure_dir(self, path: Path) -> Path:
        """Ensure parent directories exist for a file path by creating them if necessary.

        Helper method that creates all parent directories in the path hierarchy, similar
        to `mkdir -p`. This allows files to be written to paths without manually creating
        intermediate directories first.

        Parameters
        ----------
        path : Path
            Target file path for which parent directories should be created

        Returns
        -------
        Path
            The same path that was passed in, unchanged (parent directories now exist)
        """
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    # ---------- INTERNAL FORMATTERS/HELPERS ----------

    def _suffix(self, suffix: str, value: Optional[str]) -> str:
        """Create a formatted suffix string for filenames with underscore delimiters.

        Helper method that generates standardized filename suffixes in the format
        "_suffix_value". Returns an empty string if value is None or empty, allowing
        for optional suffix components in filename construction.

        Parameters
        ----------
        suffix : str
            Suffix label/key (e.g., "scenario", "language", "type")
        value : Optional[str]
            Suffix value to append (e.g., "planning", "en", "raster"). If None or empty,
            no suffix is generated

        Returns
        -------
        str
            Formatted suffix string "_suffix_value" if value is provided, otherwise empty string
        """
        if not value:
            return ""
        return f"_{suffix}_{value}"

    def _vector_extension(self, file_format: GeoVectorFormat = "shp") -> str:
        if file_format == "shp":
            return ".shp"
        if file_format == "geojson":
            return ".geojson"
        raise ValueError(
            f"Unsupported vector file format '{file_format}'. "
            "Allowed values are 'shp' and 'geojson'."
        )

    def vector_driver(self, file_format: GeoVectorFormat = "shp") -> str:
        if file_format == "shp":
            return "ESRI Shapefile"
        if file_format == "geojson":
            return "GeoJSON"
        raise ValueError(
            f"Unsupported vector file format '{file_format}'. "
            "Allowed values are 'shp' and 'geojson'."
        )

    def save_vector(
        self,
        gdf: Any,
        output_path: Path,
        file_format: GeoVectorFormat = "shp",
    ) -> None:
        """Save vectors with standardized writer behavior across the project.

        GeoJSON outputs are always written in WGS84 (EPSG:4326).
        """
        target_geojson = (
            file_format == "geojson" or output_path.suffix.lower() == ".geojson"
        )
        gdf_to_write = gdf

        if target_geojson:
            gdf_crs = getattr(gdf, "crs", None)
            if gdf_crs is not None:
                gdf_to_write = gdf.to_crs(epsg=4326)
            else:
                gdf_to_write = gdf.set_crs(epsg=4326, allow_override=True)

        gdf_to_write.to_file(
            output_path,
            driver=self.vector_driver(file_format),
            mode="w",
        )

    def resolve_existing_vector_path(self, path: Path) -> Path:
        """Resolve vector input path with fallback across supported vector formats.

        Returns the given path if it exists. If it does not exist and has a supported
        vector suffix (.shp or .geojson), tries the alternate suffix and returns that
        path if present. Otherwise returns the original path unchanged.
        """
        if path.exists():
            return path

        suffix = path.suffix.lower()
        if suffix == ".shp":
            fallback = path.with_suffix(".geojson")
            if fallback.exists():
                return fallback
        elif suffix == ".geojson":
            fallback = path.with_suffix(".shp")
            if fallback.exists():
                return fallback

        return path

    def _get_gis_source_path(self, category: str) -> Path:
        return self.GIS_SOURCE / self.short / category

    def _get_gis_export_path(self, category: str) -> Path:
        return self.GIS_EXPORT / self.short / category

    def _build_filename(
        self,
        *parts: str,
        scenario: Optional[str] = None,
        extension: str,
    ) -> str:
        """Build standardized filenames by joining components with underscores and adding extensions.

        Helper method that constructs filenames from variable parts, optionally including
        scenario suffixes, and appending file extensions. Filters out None/empty parts to
        handle optional filename components gracefully.

        Parameters
        ----------
        *parts : str
            Variable filename components to join with underscores (e.g., region code,
            energy type, descriptors). Empty or None values are automatically filtered out
        scenario : Optional[str], optional
            Scenario identifier to append as "_scenario_<value>" suffix before the extension,
            by default None
        extension : str
            File extension including the dot (e.g., ".tif", ".shp", ".xlsx", ".png")

        Returns
        -------
        str
            Complete filename with underscores joining parts, optional scenario suffix,
            and file extension
        """
        filename = "_".join(filter(None, parts))
        if scenario:
            filename += self._suffix("scenario", scenario)
        return filename + extension

    def _output_path(self, directory: Path, filename: str) -> Path:
        """Construct a full output file path and ensure its parent directory exists.

        Helper method that combines a directory path with a filename and ensures all
        parent directories are created before the file is written. Provides a consistent
        way to build output paths throughout the path management system.

        Parameters
        ----------
        directory : Path
            Target directory where the file should be located
        filename : str
            Filename including extension to append to the directory path

        Returns
        -------
        Path
            Complete file path with all parent directories created and ready for file operations
        """
        return self._ensure_dir(directory / filename)

    # ---------- GENERIC OUTPUT BUILDERS ----------

    def _output_raster(
        self,
        directory: Path,
        energy: str,
        *descriptors: str,
        scenario: Optional[str] = None,
    ) -> Path:
        """Build standardized raster (.tif) output file paths with directory creation.

        Generic helper that constructs complete raster file paths by combining region code,
        energy type, optional descriptors, and scenario suffixes into a standardized filename
        with .tif extension. Ensures parent directories exist before returning the path.

        Parameters
        ----------
        directory : Path
            Target directory where the raster file should be saved
        energy : str
            Energy type identifier (e.g., "wind", "pv")
        *descriptors : str
            Additional filename components to include (e.g., landscape names, processing levels,
            "mean", "ID123"). Joined with underscores in the final filename
        scenario : Optional[str], optional
            Scenario identifier to append as "_scenario_<value>" suffix, by default None

        Returns
        -------
        Path
            Complete raster file path with .tif extension and all parent directories created
        """
        filename = self._build_filename(
            self.short, energy, *descriptors, scenario=scenario, extension=".tif"
        )
        return self._output_path(directory, filename)

    def _output_shape(
        self,
        directory: Path,
        energy: str,
        *descriptors: str,
        scenario: Optional[str] = None,
        file_format: GeoVectorFormat = "shp",
    ) -> Path:
        """Build standardized shapefile (.shp) output file paths with directory creation.

        Generic helper that constructs complete shapefile paths by combining region code,
        energy type, optional descriptors, and scenario suffixes into a standardized filename
        with .shp extension. Ensures parent directories exist before returning the path.

        Parameters
        ----------
        directory : Path
            Target directory where the shapefile should be saved
        energy : str
            Energy type identifier (e.g., "wind", "pv")
        *descriptors : str
            Additional filename components to include (e.g., restriction types, processing levels,
            "centroid_point", "free_filtered"). Joined with underscores in the final filename
        scenario : Optional[str], optional
            Scenario identifier to append as "_scenario_<value>" suffix, by default None

        Returns
        -------
        Path
            Complete shapefile path with .shp extension and all parent directories created
        """
        filename = self._build_filename(
            self.short,
            energy,
            *descriptors,
            scenario=scenario,
            extension=self._vector_extension(file_format),
        )
        return self._output_path(directory, filename)

    def _output_map(
        self,
        directory: Path,
        *descriptors: str,
        language: str,
        mode: Literal["single", "double", "triple"] = "single",
        scenario: Optional[str] = None,
    ) -> Path:
        """Build standardized map visualization (.png) output file paths with directory creation.

        Generic helper that constructs complete map file paths by combining region code,
        descriptors, language code, and optional "double" suffix for side-by-side comparison
        maps. Generates PNG filenames with scenario suffixes and ensures parent directories exist.

        Parameters
        ----------
        directory : Path
            Target directory where the map visualization should be saved
        *descriptors : str
            Additional filename components to include (e.g., energy type, landscape names,
            "comparison", "agreement"). Joined with underscores in the final filename
        language : str
            Language code for map labels (e.g., "en", "de")
        double : bool, optional
            Whether to create a double/side-by-side comparison map. If True, appends "double"
            to the filename, by default False
        scenario : Optional[str], optional
            Scenario identifier to append as "_scenario_<value>" suffix, by default None

        Returns
        -------
        Path
            Complete map file path with .png extension and all parent directories created
        """
        parts = [self.short, *descriptors, language]
        if mode == "double" and mode != "triple":
            parts.append("double")
        if mode == "triple":
            parts.append("triple")
        filename = self._build_filename(
            *parts,
            scenario=scenario,
            extension=".png",
        )
        return self._output_path(directory, filename)

    # ---------- BASE INPUT FILEPATHS ----------

    @property
    def _lq_table(self) -> Path:
        return self.DATA_SOURCE / f"LQ_{self.short}.xlsx"

    @property
    def _csv_survey_results(self) -> Path:
        return self.DATA_SOURCE / f"{self.short}_complete.csv"

    @property
    def _shapes(self) -> Path:
        return self._get_gis_source_path("shapes")

    @property
    def _geojson(self) -> Path:
        return self._get_gis_source_path("geojson")

    @property
    def _aoi(self) -> Path:
        return self._get_gis_source_path("aoi.shp")

    @property
    def _aoi_county(self) -> Path:
        return self._get_gis_source_path("aoi_county.shp")

    @property
    def _wea(self) -> Path:
        return self._get_gis_source_path("wea.shp")

    @property
    def cities(self) -> Path:
        return self._get_gis_source_path("cities.shp")

    @property
    def _windzones(self) -> Path:
        return self._get_gis_source_path("wind_suitability_zone.shp")

    # ---------- SPECIFIC INPUT FILES ----------

    def _scenario_table(self, scenario: str) -> Path:
        return self.DATA_SOURCE / f"LQ_{self.short}_scenario_{scenario}.xlsx"

    def get_scenario_distance_files(
        self,
        scenario: Optional[str],
    ) -> Optional[List[str]]:
        """Get list of available distance settlement shapefiles for region+scenario.

        Returns the list of shapefile names available as distance-buffered alternatives
        for the specified region and scenario. These may be used in place of default
        area code shapefiles when the area code appears in the restriction's area code
        list.

        Parameters
        ----------
        scenario : Optional[str]
            Scenario name, or None for default (no distance files)

        Returns
        -------
        Optional[List[str]]
            List of shapefile names if region+scenario has distance files, None otherwise
        """
        if scenario is None:
            return None
        region_overrides = SCENARIO_DISTANCE_OVERRIDES.get(self.short)
        if not region_overrides:
            return None
        return region_overrides.get(scenario)

    def get_region_distance_files(self) -> Optional[List[str]]:
        """Get all scenario-specific distance shapefiles defined for this region."""
        region_overrides = SCENARIO_DISTANCE_OVERRIDES.get(self.short)
        if not region_overrides:
            return None

        distance_files: List[str] = []
        for shapefile_names in region_overrides.values():
            distance_files.extend(shapefile_names)

        return distance_files or None

    def get_standard_distance_files(self) -> Optional[List[str]]:
        """Get the standard distance shapefiles defined for this region."""
        return STANDARD_DISTANCE_FILES.get(self.short)

    # ---------- DERIVED / CONTEXT-SPECIFIC FILES ----------

    def _pv_free_overlay(
        self,
        scenario: Optional[str] = None,
        file_format: GeoVectorFormat = "shp",
    ) -> Path:
        filename = self._build_filename(
            self.short,
            "pv_free_overlay",
            scenario=scenario,
            extension=self._vector_extension(file_format),
        )
        return self._output_path(self._restriction_shapes, filename)

    @property
    def _exc_path(self) -> Path:
        return self._landscape_services / "LQ" / "EXC.shp"

    # ---------- INTERNAL BASE DIRS ----------
    ## ------ MAPS ------

    @property
    def _maps_root(self) -> Path:
        return self.PLOTS / "maps" / self.short

    def _get_maps_dir(self, category: str) -> Path:
        return self._maps_root / category

    ## ------ GIS EXPORTS ------

    @property
    def _landscape_services(self) -> Path:
        return self._get_gis_export_path("landscape services")

    @property
    def _ls_dir(self) -> Path:
        return self._landscape_services / "LS"

    @property
    def _lq_dir(self) -> Path:
        return self._landscape_services / "LQ"

    @property
    def _survey(self) -> Path:
        return self._get_gis_export_path("survey")

    @property
    def _raster_survey(self) -> Path:
        return self._survey / "raster"

    @property
    def _raster_subset(self) -> Path:
        return self._raster_survey / "subset"

    @property
    def _raster_landscape_dir(self) -> Path:
        return self._raster_survey / "landscape"

    @property
    def _raster_id_dir(self) -> Path:
        return self._raster_survey / "id"

    @property
    def _raster_single_id_dir(self) -> Path:
        return self._raster_survey / "id" / "single_value_ids"

    @property
    def _restriction(self) -> Path:
        return self._get_gis_export_path("restriction")

    @property
    def _restriction_shapes(self) -> Path:
        return self._restriction / "shapes"

    @property
    def _pv_centroids(self) -> Path:
        return self._restriction_shapes / "pv_centroids"

    @property
    def _negotiation(self) -> Path:
        return self._get_gis_export_path("negotiation")

    @property
    def _negotiation_shapes(self) -> Path:
        return self._negotiation / "shapes"

    @property
    def _negotiation_raster(self) -> Path:
        return self._negotiation / "raster"

    @property
    def _negotiation_tables(self) -> Path:
        return self._negotiation / "tables"

    @property
    def _excel(self) -> Path:
        return self.DATA_EXPORT / "excel"

    @property
    def _statistics(self) -> Path:
        return self._excel / "statistics"

    ## ------ PLOTS ------

    @property
    def _plots_cluster(self) -> Path:
        return self.PLOTS / "cluster"

    @property
    def _plots_heatmaps(self) -> Path:
        return self.PLOTS / "heatmaps"

    @property
    def _plots_boxplots(self) -> Path:
        return self.PLOTS / "boxplots"

    # ---------- BASE OUTPUT FILEPATHS ----------
    ## ------ LANDSCAPE SERVICES ------

    def ls_out(self, ls: str, file_format: GeoVectorFormat = "shp") -> Path:
        return self._ensure_dir(
            self._ls_dir / f"{ls}{self._vector_extension(file_format)}"
        )

    def lq_out(self, lq: str, file_format: GeoVectorFormat = "shp") -> Path:
        return self._ensure_dir(
            self._lq_dir / f"{lq}{self._vector_extension(file_format)}"
        )

    def lq_full_out(self, file_format: GeoVectorFormat = "shp") -> Path:
        return self._ensure_dir(
            self._landscape_services / f"LQ{self._vector_extension(file_format)}"
        )

    ## ------ RASTER PROCESSING ------

    def gis_means_out(self, group: str) -> Path:
        filename = self._build_filename(self.short, "means", group, extension=".xlsx")
        return self._output_path(self._excel, filename)

    def raster_id_single_value_out(
        self, *, energy: str, landscape: str, id_nr: str
    ) -> Path:
        return self._output_raster(
            self._raster_single_id_dir, energy, f"ID{id_nr}", landscape
        )

    def raster_landscape_mean_out(self, energy: str, landscape: str) -> Path:
        return self._output_raster(
            self._raster_landscape_dir, energy, landscape, "mean"
        )

    def raster_mean_out(self, energy: str) -> Path:
        return self._output_raster(self._raster_survey, energy, "landscapes_mean")

    def raster_mean_id_out(self, energy: str, id_nr: str) -> Path:
        return self._output_raster(self._raster_id_dir, energy, f"ID{id_nr}", "mean")

    def raster_mean_subset_out(
        self,
        energy: str,
        subset: str,
        data: str,
        column: Optional[str],
    ) -> Path:
        """Build output paths for mean suitability rasters of respondent subsets.

        Generates raster file paths for survey data subsets grouped by clustering results
        or by specific attribute columns (e.g., category, field). Organizes output into
        subdirectories based on the grouping method to maintain clear data organization.

        Parameters
        ----------
        energy : str
            Energy type identifier (e.g., "wind", "pv")
        subset : str
            Subset identifier (e.g., cluster number "1", "2" or attribute value)
        data : str
            Data grouping method. Use "cluster" for cluster-based subsets, or "columns"
            for attribute-based subsets
        column : Optional[str]
            Column name for attribute-based subsets (e.g., "category", "field").
            Required when data != "cluster", must be None when data == "cluster"

        Returns
        -------
        Path
            Complete raster file path in raster_subset/<folder>/ directory structure,
            where folder is "cluster" or the column name

        Raises
        ------
        ValueError
            If column is None when data != "cluster" (column name required for
            attribute-based subsets)
        """
        folder = "cluster" if data == "cluster" else column
        if folder is None:
            raise ValueError("column cannot be None when data != 'cluster'")
        return self._output_raster(
            (self._raster_subset / folder), energy, subset, "mean"
        )

    ## ------ RESTRICTIONS PROCESSING ------

    def restrictions_out(
        self,
        energy: str,
        restriction: str,
        level: str,
        scenario: Optional[str] = None,
        file_format: GeoVectorFormat = "shp",
    ) -> Path:
        """Build output paths for restriction zone shapefiles with hierarchical naming.

        Generates shapefile paths for spatial restriction zones used in renewable energy
        planning. Handles both individual restriction type/level combinations and fully
        merged restriction maps. Uses special naming conventions when outputting merged
        restriction maps.

        Parameters
        ----------
        energy : str
            Energy type identifier (e.g., "wind", "pv")
        restriction : str
            Restriction type identifier (e.g., "exc", "res", "free", "merged"). Use "merged"
            for fully combined restriction maps containing all restriction types
        level : str
            Processing level identifier (e.g., "base", "dissolved", "overlay"). Cannot be
            "merged" unless restriction is also "merged"
        scenario : Optional[str], optional
            Scenario identifier to append as "_scenario_<value>" suffix, by default None

        Returns
        -------
        Path
            Complete shapefile path in restriction_shapes directory with appropriate
            descriptors based on whether restriction is merged or individual

        Raises
        ------
        ValueError
            If level="merged" when restriction != "merged" (merged level only valid for
            merged restriction maps)
        """
        if restriction == "merged":
            return self._output_shape(
                self._restriction_shapes,
                energy,
                "restrictions",
                scenario=scenario,
                file_format=file_format,
            )
        else:
            if level == "merged":
                raise ValueError("level='merged' is only valid if restriction='merged'")
            return self._output_shape(
                self._restriction_shapes,
                energy,
                restriction,
                level,
                scenario=scenario,
                file_format=file_format,
            )

    def pv_centroids_points_out(
        self,
        scenario: Optional[str] = None,
        file_format: GeoVectorFormat = "shp",
    ) -> Path:
        return self._output_shape(
            self._pv_centroids,
            "pv",
            "centroid_point",
            scenario=scenario,
            file_format=file_format,
        )

    def pv_centroids_filtered_out(
        self,
        scenario: Optional[str] = None,
        file_format: GeoVectorFormat = "shp",
    ) -> Path:
        return self._output_shape(
            self._pv_centroids,
            "pv",
            "free_filtered_centroids_polygon",
            scenario=scenario,
            file_format=file_format,
        )

    def mean_per_landscape_excel_out(self) -> Path:
        return self._ensure_dir(
            self._excel / f"{self.short}_mean_values_landscape_energy.xlsx"
        )

    ## ------ NEGOTIATION PROCESSING ------

    def shape_restriction_numerical_out(
        self,
        energy: str,
        how: str,
        scenario: Optional[str],
        file_format: GeoVectorFormat = "shp",
    ) -> Path:
        return self._output_shape(
            self._negotiation_shapes,
            energy,
            "restriction_numerical",
            how,
            scenario=scenario,
            file_format=file_format,
        )

    def rasterized_restriction_out(
        self, energy: str, how: str, scenario: Optional[str]
    ) -> Path:
        return self._output_raster(
            self._negotiation_raster,
            energy,
            "restriction_numerical",
            how,
            scenario=scenario,
        )

    def agreement_out(
        self, energy: str, restriction: Optional[str], scenario: Optional[str]
    ) -> Path:
        parts = [energy, "agreement"]
        if restriction:
            parts.extend(restriction)
        return self._output_raster(self._negotiation_raster, *parts, scenario=scenario)

    def raster_classified_out(
        self, energy: str, scenario: Optional[str] = None
    ) -> Path:
        return self._output_raster(
            self._negotiation_raster, energy, "landscapes_classified", scenario=scenario
        )

    def comparison_match_simple_out(
        self, energy: str, scenario: Optional[str] = None
    ) -> Path:
        return self._output_raster(
            self._negotiation_raster, energy, "match", scenario=scenario
        )

    def comparison_out_full(self, energy: str, scenario: Optional[str] = None) -> Path:
        return self._output_raster(
            self._negotiation_raster, energy, "comparison_full", scenario=scenario
        )

    def comparison_out_match(self, energy: str, scenario: Optional[str] = None) -> Path:
        return self._output_raster(
            self._negotiation_raster, energy, "comparison_match", scenario=scenario
        )

    def comparison_out_nomatch(
        self, energy: str, scenario: Optional[str] = None
    ) -> Path:
        return self._output_raster(
            self._negotiation_raster, energy, "comparison_nomatch", scenario=scenario
        )

    def comparison_csv_out(self, energy: str, scenario: Optional[str] = None) -> Path:
        filename = self._build_filename(
            self.short, energy, "comparison", scenario=scenario, extension=".csv"
        )
        return self._output_path(self._negotiation_tables, filename)

    ## ----- STATISTICS OUTPUTS ------

    def _count_table_out(self, column: str) -> Path:
        return self._output_path(
            self._excel, f"{self.short}_{column}_value_counts.xlsx"
        )

    def mann_whitney_u_out(self, energy: str, input_data) -> Path:
        parts = (
            ["MWU", energy, input_data]
            if input_data == "region"
            else ["MWU", self.short, energy, input_data]
        )
        filename = self._build_filename(
            *parts,
            extension=".xlsx",
        )
        return self._output_path(self._statistics, filename)

    def wilcoxon_out(self) -> Path:
        filename = self._build_filename(
            self.short, "wilcoxon_results_energy_pairwise", extension=".xlsx"
        )
        return self._output_path(self._statistics, filename)

    def friedman_out(self, energy) -> Path:
        filename = self._build_filename(
            self.short,
            energy,
            "wilcoxon_results_landscapes_pairwise",
            extension=".xlsx",
        )
        return self._output_path(self._statistics, filename)

    ## ------ PLOT OUTPUTS ------

    def plot_cluster_out(self, *, language: str) -> Path:
        filename = self._build_filename("cluster_plot", language, extension=".png")
        return self._output_path(self._plots_cluster, filename)

    def plot_heatmap_out(self, *, energy: str) -> Path:
        filename = self._build_filename(
            self.short, energy, "heatmap_plot", "pairwise_wilcoxon", extension=".png"
        )
        return self._output_path(self._plots_heatmaps, filename)

    def plot_boxplot_out(self, *, energy: str, input_data: str, language: str) -> Path:
        parts = (
            ["boxplot", energy, input_data, language]
            if input_data == "region"
            else ["boxplot", self.short, energy, input_data, language]
        )
        filename = self._build_filename(*parts, extension=".png")
        return self._output_path(self._plots_boxplots, filename)

    def plot_boxplot_single_out(self, language: str) -> Path:
        filename = self._build_filename(
            "boxplot_landscapes_single_region", language, extension=".png"
        )
        return self._output_path(self._plots_boxplots, filename)

    # ---------- DISPATCHER FOR FILEPATH SELECTION ----------

    def _select_raster_path(
        self,
        energy: str,
        *,
        landscape: Optional[str] = None,
        category: Optional[str] = None,
        field: Optional[str] = None,
        id_nr: Optional[str] = None,
        cluster: Optional[str] = None,
    ) -> Path:
        """Dispatch to appropriate raster path builder based on aggregation level.

        Router method that selects the correct raster output path based on which optional
        parameter is provided. Implements a hierarchical dispatch system with priority order:
        landscape > category > field > id_nr > cluster > aggregate mean. Used to simplify
        path selection logic in processing pipelines.

        Parameters
        ----------
        energy : str
            Energy type identifier (e.g., "wind", "pv")
        landscape : Optional[str], optional
            Landscape name for individual landscape mean rasters (highest priority),
            by default None
        category : Optional[str], optional
            Category value for category-based subset rasters (second priority),
            by default None
        field : Optional[str], optional
            Field value for field-based subset rasters (third priority), by default None
        id_nr : Optional[str], optional
            Respondent ID number for individual respondent mean rasters (fourth priority),
            by default None
        cluster : Optional[str], optional
            Cluster identifier for cluster-based subset rasters (fifth priority),
            by default None

        Returns
        -------
        Path
            Raster file path corresponding to the first non-None parameter in priority order,
            or aggregate mean path if all parameters are None
        """
        if landscape is not None:
            return self.raster_landscape_mean_out(energy, landscape)
        elif category is not None:
            return self.raster_mean_subset_out(energy, category, "columns", "category")
        elif field is not None:
            return self.raster_mean_subset_out(energy, field, "columns", "field")
        elif id_nr is not None:
            return self.raster_mean_id_out(energy, id_nr)
        elif cluster is not None:
            return self.raster_mean_subset_out(energy, cluster, "cluster", "")
        else:
            return self.raster_mean_out(energy)

    def _map_out(
        self,
        kind: PlotKind,
        *,
        energy: Optional[str] = None,
        language: str,
        mode: Literal["single", "double", "triple"] = "single",
        landscape: Optional[str] = None,
        category: Optional[str] = None,
        field: Optional[str] = None,
        id_nr: Optional[str] = None,
        cluster: Optional[str] = None,
        restriction: Optional[str] = None,
        level: Optional[str] = None,
        agreement: Optional[str] = None,
        comparison: Optional[str] = None,
        scenario: Optional[str] = None,
    ) -> Path:
        """Build map visualization output paths for all supported map types with kind-based dispatch.

        Unified map path builder that handles multiple map kinds through a dispatching system.
        Supports single-parameter kinds (landscape, category, field, id_nr, cluster), simple
        kinds (mean, match, comparison), and multi-parameter kinds (restriction, agreement).
        Validates required parameters based on kind and constructs appropriate filename descriptors.

        Parameters
        ----------
        kind : PlotKind
            Type of map visualization to generate (e.g., "landscape", "mean", "restriction",
            "agreement", "comparison", "match", "category", "field", "id_nr", "cluster")
        language : str
            Language code for map labels (e.g., "en", "de")
        energy : Optional[str], optional
            Energy type identifier (e.g., "wind", "pv"). Required for most kinds except
            when mode="double" with single-parameter kinds, by default None
        mode : Literal["single", "double", "triple"], optional
            Layout mode. "single" creates one subplot for a specified energy type. "double"
            creates two side-by-side subplots for wind and PV comparison with synchronized
            styling and shared legends. "triple" creates three side-by-side subplots showing
            comparison_full, comparison_match, and comparison_nomatch (only for kind="comparison"),
            with colorbar and map elements displayed only on the rightmost subplot, by default "single"
        landscape : Optional[str], optional
            Landscape name for kind="landscape" maps. Required when kind="landscape",
            by default None
        category : Optional[str], optional
            Category value for kind="category" maps. Required when kind="category",
            by default None
        field : Optional[str], optional
            Field value for kind="field" maps. Required when kind="field", by default None
        id_nr : Optional[str], optional
            Respondent ID number for kind="id_nr" maps. Required when kind="id_nr",
            by default None
        cluster : Optional[str], optional
            Cluster identifier for kind="cluster" maps. Required when kind="cluster",
            by default None
        restriction : Optional[str], optional
            Restriction type for kind="restriction" maps (e.g., "exc", "res", "free", "merged").
            Required when kind="restriction", by default None
        level : Optional[str], optional
            Processing level for kind="restriction" maps (e.g., "base", "dissolved", "overlay").
            Required when kind="restriction", by default None
        agreement : Optional[str], optional
            Agreement descriptor for kind="agreement" maps. Optional additional descriptor
            appended to agreement maps, by default None
        scenario : Optional[str], optional
            Scenario identifier to append as "_scenario_<value>" suffix, by default None
        comparison : Optional[str], optional
            Comparison type for kind="comparison" maps. Required when kind="comparison",
            by default None

        Returns
        -------
        Path
            Complete map file path in appropriate subdirectory with .png extension,
            organized by kind

        Raises
        ------
        ValueError
            If kind is one of the single-parameter kinds (landscape, category, field, id_nr,
            cluster) but the corresponding parameter is None
        ValueError
            If kind="restriction" but restriction or level parameters are None
        ValueError
            If kind is not a recognized/supported PlotKind value
        """

        directory = self._get_maps_dir(kind)

        # Collect all parameters in a dictionary for easy access
        params = {
            "landscape": landscape,
            "category": category,
            "field": field,
            "id_nr": id_nr,
            "cluster": cluster,
            "restriction": restriction,
            "level": level,
            "agreement": agreement,
            "comparison": comparison,
        }

        # Single-parameter kinds with double/single logic
        single_param_kinds = {"landscape", "category", "field", "id_nr", "cluster"}
        if kind in single_param_kinds:
            param = params[kind]
            if param is None:
                raise ValueError(f"kind='{kind}' requires {kind}=... parameter")

            descriptor = param
            if kind == "id_nr":
                descriptor = f"ID{param}"
            elif kind == "cluster":
                descriptor = f"cluster{param}"

            parts = [descriptor] if mode == "double" else [energy, descriptor]

        # Simple kinds with no required parameters
        elif kind == "mean":
            parts = ["mean"] if mode == "double" else [energy, "mean"]
        elif kind == "match":
            parts = [energy, "comparison_match"]
        elif kind == "comparison":
            parts = [energy, "comparison"]

        # Multi-parameter kinds
        elif kind == "restriction":
            if restriction is None or level is None:
                raise ValueError(
                    "kind='restriction' requires restriction and level parameters"
                )
            parts = (
                [energy, "merged"]
                if restriction == "merged"
                else [energy, restriction, level]
            )
            if mode != "single":
                parts.remove(
                    energy
                )  # Remove energy for double/triple mode to avoid redundancy in file name

        elif kind == "agreement":
            if agreement is None:
                raise ValueError("kind='agreement' requires agreement parameter")
            parts = [energy, "agreement"]
            if agreement:
                parts.append(agreement)

        elif kind == "comparison":
            if comparison is None:
                raise ValueError("kind='comparison' requires comparison parameter")
            parts = [energy, "comparison"]
            if comparison:
                parts.append(comparison)

        else:
            raise ValueError(f"Unsupported kind='{kind}'")

        return self._output_map(
            directory, *parts, language=language, mode=mode, scenario=scenario
        )

    ### ----- SINGLE LANDSCAPE MAPS ------

    def lq_landscape_map_out(self, lq: str) -> Path:

        filename = self._build_filename(
            self.short,
            lq,
            "map",
            extension=".png",
        )
        return self._output_path(
            self._get_maps_dir("landscape services") / "LQ", filename
        )

    def ls_landscape_map_out(self, ls: str) -> Path:

        filename = self._build_filename(
            self.short,
            ls,
            "map",
            extension=".png",
        )
        return self._output_path(
            self._get_maps_dir("landscape services") / "LS", filename
        )

    def ac_landscape_map_out(self, ac: str) -> Path:

        filename = self._build_filename(
            self.short,
            f"AC{ac}",
            "map",
            extension=".png",
        )
        return self._output_path(
            self._get_maps_dir("landscape services") / "AC", filename
        )
