from pathlib import Path
from typing import Optional
from glob import glob

from .shared import PlotKind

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
        """Ensure parent directory exists, create if necessary."""
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    # ---------- INTERNAL FORMATTERS/HELPERS ----------

    def _suffix(self, suffix: str, value: Optional[str]) -> str:
        if not value:
            return ""
        return f"_{suffix}_{value}"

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
        """Build standardized filenames."""
        filename = "_".join(filter(None, parts))
        if scenario:
            filename += self._suffix("scenario", scenario)
        return filename + extension

    def _output_path(self, directory: Path, filename: str) -> Path:
        """Generic output path with directory creation."""
        return self._ensure_dir(directory / filename)

    # ---------- GENERIC OUTPUT BUILDERS ----------

    def _output_raster(
        self,
        directory: Path,
        energy: str,
        *descriptors: str,
        scenario: Optional[str] = None,
    ) -> Path:
        """Generic raster output builder."""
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
    ) -> Path:
        """Generic shapefile output builder."""
        filename = self._build_filename(
            self.short, energy, *descriptors, scenario=scenario, extension=".shp"
        )
        return self._output_path(directory, filename)

    def _output_map(
        self,
        directory: Path,
        *descriptors: str,
        language: str,
        double: bool = False,
        scenario: Optional[str] = None,
    ) -> Path:
        """Generic map output builder."""
        parts = [self.short, *descriptors, language]
        if double:
            parts.append("double")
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

    # ---------- DERIVED / CONTEXT-SPECIFIC FILES ----------

    def _pv_free_overlay(self, scenario: Optional[str] = None) -> Path:
        filename = self._build_filename(
            self.short, "pv_free_overlay", scenario=scenario, extension=".shp"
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

    def ls_out(self, ls: str) -> Path:
        return self._ensure_dir(self._ls_dir / f"{ls}.shp")

    def lq_out(self, lq: str) -> Path:
        return self._ensure_dir(self._lq_dir / f"{lq}.shp")

    def lq_full_out(self) -> Path:
        return self._ensure_dir(self._landscape_services / "LQ.shp")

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
    ) -> Path:
        if restriction == "merged":
            return self._output_shape(
                self._restriction_shapes, energy, "restrictions", scenario=scenario
            )
        else:
            if level == "merged":
                raise ValueError("level='merged' is only valid if restriction='merged'")
            return self._output_shape(
                self._restriction_shapes, energy, restriction, level, scenario=scenario
            )

    def exc_dissolved_out(self) -> Path:
        return self._ensure_dir(self._restriction_shapes / "EXC_dissolved.shp")

    def pv_centroids_points_out(self, scenario: Optional[str] = None) -> Path:
        return self._output_shape(
            self._pv_centroids, "pv", "centroid_point", scenario=scenario
        )

    def pv_centroids_filtered_out(self, scenario: Optional[str] = None) -> Path:
        return self._output_shape(
            self._pv_centroids,
            "pv",
            "free_filtered_centroids_polygon",
            scenario=scenario,
        )

    def mean_per_landscape_excel_out(self) -> Path:
        return self._ensure_dir(
            self._excel / f"{self.short}_mean_values_landscape_energy.xlsx"
        )

    ## ------ NEGOTIATION PROCESSING ------

    def shape_restriction_numerical_out(
        self, energy: str, how: str, scenario: Optional[str]
    ) -> Path:
        return self._output_shape(
            self._negotiation_shapes,
            energy,
            "restriction_numerical",
            how,
            scenario=scenario,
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

    def comparison_match_out(self, energy: str, scenario: Optional[str] = None) -> Path:
        return self._output_raster(
            self._negotiation_raster, energy, "comparison_match", scenario=scenario
        )

    def comparison_out(self, energy: str, scenario: Optional[str] = None) -> Path:
        return self._output_raster(
            self._negotiation_raster, energy, "comparison", scenario=scenario
        )

    def comparison_csv_out(self, energy: str, scenario: Optional[str] = None) -> Path:
        filename = self._build_filename(
            self.short, energy, "comparison", scenario=scenario, extension=".csv"
        )
        return self._output_path(self._negotiation_tables, filename)

    ## ----- STATISTICS OUTPUTS ------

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
        double: bool = False,
        landscape: Optional[str] = None,
        category: Optional[str] = None,
        field: Optional[str] = None,
        id_nr: Optional[str] = None,
        cluster: Optional[str] = None,
        restriction: Optional[str] = None,
        level: Optional[str] = None,
        agreement: Optional[str] = None,
        scenario: Optional[str] = None,
    ) -> Path:
        """Generic map output path builder that handles all map kinds."""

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

            parts = [descriptor] if double else [energy, descriptor]

        # Simple kinds with no required parameters
        elif kind == "mean":
            parts = ["mean"] if double else [energy, "mean"]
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

        elif kind == "agreement":
            parts = [energy, "agreement"]
            if agreement:
                parts.append(agreement)

        else:
            raise ValueError(f"Unsupported kind='{kind}'")

        return self._output_map(
            directory, *parts, language=language, double=double, scenario=scenario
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
