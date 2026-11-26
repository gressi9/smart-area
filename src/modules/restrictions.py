# modules/restrictions.py

from pathlib import Path
import time
from typing import Dict, List, TYPE_CHECKING, Optional, Union

import geopandas as gpd
import pandas as pd
from pyproj import CRS
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

if TYPE_CHECKING:
    from main import Main


# import custom utility functions
from core.utils import (
    quick_plot,
    validate_inputs,
    convert_string_to_list,
)

from config import scenarios
from config.paths import GeoVectorFormat

from pipeline import pipeline_step


class Restrictions:
    def __init__(self, main: "Main"):
        self.main = main
        self._overlay_cache: Dict[tuple[str, str], gpd.GeoDataFrame] = {}

    def _get_cached_layer(self, cache_key: tuple[str, str], loader) -> gpd.GeoDataFrame:
        """Load, cache, and return a GeoDataFrame copy for overlay use."""
        cached = self._overlay_cache.get(cache_key)
        if cached is not None:
            return cached.copy()

        layer = loader()
        self._overlay_cache[cache_key] = layer
        return layer.copy()

    def _select_restrictions_shape_output(
        self,
        energy: str,
        scenario: Optional[str] = None,
        res_to_create: Optional[Union[str, List[str]]] = None,
        save_format: GeoVectorFormat = "shp",
    ) -> Dict[str, Path]:
        """Return output file paths for restriction shapefiles without performing I/O operations.

        Lightweight helper method that determines the expected output file paths for restriction
        shapefiles. Used by the pipeline system to resolve dependencies and validate outputs
        without reading or creating actual files.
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
        if res_to_create:
            validate_inputs(
                res_to_create,
                self.main.ls.key_list_restrictions,
                "res_to_create",
            )
        # don't call heavy IO; just build the list to validate/iterate
        restrictions_list = (
            convert_string_to_list(res_to_create)
            if res_to_create
            else self.main.ls.key_list_restrictions
        )

        results: Dict[str, Path] = {}

        for restriction in restrictions_list:
            if res_to_create and restriction not in res_to_create:
                continue
            save_fn = self.main.paths.restrictions_out(
                energy,
                restriction,
                "base",
                scenario,
                file_format=save_format,
            )
            results[restriction] = save_fn

        return results

    @pipeline_step(
        output=lambda self, **kw: self._select_restrictions_shape_output(
            energy=kw.get("energy"),
            scenario=kw.get("scenario"),
            res_to_create=kw.get("res_to_create"),
            save_format=kw.get("save_format", "shp"),
        ),
        deps=["ls.create_full_lq"],
    )
    def select_restrictions_shape(
        self,
        energy: str,
        scenario: Optional[str] = None,
        res_to_create: Optional[Union[str, List[str]]] = None,
        save_format: GeoVectorFormat = "shp",
        save: bool = False,
        plotter: bool = False,
    ) -> Dict[str, Path]:
        """Select and extract restriction area shapefiles based on landscape quality classifications.

        Filters the full landscape quality shapefile to extract specific restriction zones
        (exclusion, restricted, or free areas) for renewable energy development based on
        area codes. Creates individual shapefiles for each restriction type and optionally
        visualizes and saves them.

        Parameters
        ----------
        energy : str
            Energy type, either "wind" or "pv"
        scenario : Optional[str], optional
            Scenario name for different restriction configurations (e.g., spatial planning
            scenarios), by default None
        res_to_create : Optional[Union[str, List[str]]], optional
            Specific restriction(s) to process - can be a single restriction name or list of
            names (e.g., "exc", "res", "free"). If None, processes all restrictions, by default None
        save : bool, optional
            Whether to save the restriction shapefiles to disk, by default False
        plotter : bool, optional
            Whether to display plots of the restriction areas, by default False

        Returns
        -------
        Dict[str, Path]
            Dictionary mapping restriction names (keys) to their output shapefile paths (values)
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
        if res_to_create:
            validate_inputs(
                res_to_create,
                self.main.ls.key_list_restrictions,
                "res_to_create",
            )
        restrictions_list = (
            convert_string_to_list(res_to_create)
            if res_to_create
            else self.main.ls.key_list_restrictions
        )

        results: Dict[str, Path] = {}
        area_codes_restriction = self.main.ls.get_area_codes_restriction(
            scenario=scenario
        )
        shp_lq = gpd.read_file(
            self.main.paths.resolve_existing_vector_path(
                self.main.paths.lq_full_out(file_format=save_format)
            )
        )

        for restriction in restrictions_list:
            if res_to_create and restriction not in res_to_create:
                continue
            save_fn = self.main.paths.restrictions_out(
                energy,
                restriction,
                "base",
                scenario,
                file_format=save_format,
            )
            plot_title = f"Shape for {energy} {restriction} in {self.main.region} (scenario: {scenario})"

            # Get table-based area codes for this restriction (table is source of truth)
            restriction_ac_list = area_codes_restriction[energy][restriction]

            # Check if scenario has distance settlement shapefiles available
            distance_files = self.main.paths.get_scenario_distance_files(
                scenario=scenario
            )

            if distance_files:
                # Build mapping of area code to distance shapefile name
                # Pattern: SELQ_<area_code>_..._<distance>.shp
                distance_by_ac = {}
                for fname in distance_files:
                    # Extract area code from filename (e.g., SELQ_2410_... -> 2410)
                    parts = fname.split("_")
                    if len(parts) >= 2 and parts[0] == "SELQ" and parts[1].isdigit():
                        area_code = int(parts[1])
                        distance_by_ac[area_code] = fname

                # Load area codes from table, substituting distance files where available
                frames = []
                for ac in restriction_ac_list:
                    if ac in distance_by_ac:
                        # Use distance file for this area code
                        distance_path = self.main.paths._shapes / distance_by_ac[ac]
                        resolved_path = self.main.paths.resolve_existing_vector_path(
                            distance_path
                        )
                        if not resolved_path.exists():
                            raise FileNotFoundError(
                                f"Distance shapefile not found: {distance_path}"
                            )
                        try:
                            dist_gdf = gpd.read_file(resolved_path)
                            if (
                                dist_gdf.crs is not None
                                and dist_gdf.crs != self.main.crs
                            ):
                                dist_gdf = dist_gdf.to_crs(self.main.crs)
                            frames.append(dist_gdf)
                        except Exception as e:
                            print(
                                f"Warning: Failed to read distance shapefile {distance_path}: {e}"
                            )
                    else:
                        # No distance file for this area code, use default
                        ac_shp = shp_lq[shp_lq["AREA_CODE"] == ac]
                        if not ac_shp.empty:
                            frames.append(ac_shp)

                if frames:
                    selected_shp = pd.concat(frames, ignore_index=True)
                    selected_shp = gpd.GeoDataFrame(
                        selected_shp, geometry="geometry", crs=self.main.crs
                    )
                else:
                    raise ValueError(f"No valid shapefiles loaded for {restriction}")
            else:
                # No distance files for this scenario; use standard table-based selection
                selected_shp = shp_lq[shp_lq["AREA_CODE"].isin(restriction_ac_list)]

            if plotter:
                quick_plot("shape", selected_shp, plot_title)
            if save:
                self.main.paths.save_vector(
                    selected_shp, save_fn, file_format=save_format
                )

            results[restriction] = save_fn

        return results

    def _load_texc_mask(
        self,
        save_format: GeoVectorFormat,
    ) -> gpd.GeoDataFrame:
        """Load technical exclusion mask for overlay subtraction."""
        texc_source_fp = self.main.paths.resolve_existing_vector_path(
            self.main.paths.lq_out("EXC", file_format=save_format)
        )
        cache_key = ("texc-mask", str(texc_source_fp))

        def _load_texc() -> gpd.GeoDataFrame:
            return gpd.read_file(texc_source_fp)

        texc_source = self._get_cached_layer(cache_key, _load_texc)
        return texc_source.dissolve()[["geometry"]]

    def _compute_overlay_layers(
        self,
        energy: str,
        scenario: Optional[str],
        restrictions_list: List[str],
        save_format: GeoVectorFormat,
    ) -> Dict[str, gpd.GeoDataFrame]:
        """Compute overlayed restriction layers using geopandas.overlay with make_valid."""
        texc_shp = self._load_texc_mask(save_format)

        needed: set[str] = set()
        for restriction in restrictions_list:
            if restriction == "exc":
                needed.update(["exc"])
            elif restriction == "res":
                needed.update(["res", "exc"])
            elif restriction == "free":
                needed.update(["free", "res", "exc"])
            else:
                raise ValueError(f"Invalid restriction value: {restriction}")

        needed_list = [r for r in self.main.ls.key_list_restrictions if r in needed]

        base_shape_fps = self._select_restrictions_shape_output(
            energy,
            scenario,
            needed_list,
            save_format=save_format,
        )

        base_shapes: Dict[str, gpd.GeoDataFrame] = {}
        for restriction in needed_list:
            base_fp = base_shape_fps[restriction]
            resolved_base_fp = self.main.paths.resolve_existing_vector_path(base_fp)
            cache_key = ("base-shape", str(resolved_base_fp))

            def _load_base_shape() -> gpd.GeoDataFrame:
                return gpd.read_file(resolved_base_fp)

            base_shapes[restriction] = self._get_cached_layer(
                cache_key,
                _load_base_shape,
            )

        mask_shapes = {key: value[["geometry"]] for key, value in base_shapes.items()}

        overlay_results: Dict[str, gpd.GeoDataFrame] = {}
        for restriction in restrictions_list:
            overlay = base_shapes[restriction].copy()

            if restriction == "exc":
                subtraction_layers = [texc_shp]
            elif restriction == "res":
                subtraction_layers = [mask_shapes["exc"], texc_shp]
            elif restriction == "free":
                subtraction_layers = [
                    mask_shapes["res"],
                    mask_shapes["exc"],
                    texc_shp,
                ]
            else:
                raise ValueError(f"Invalid restriction value: {restriction}")

            for layer in subtraction_layers:
                if overlay.crs is not None and overlay.crs != layer.crs:
                    layer = layer.to_crs(overlay.crs)
                if overlay.empty:
                    break
                overlay = gpd.overlay(overlay, layer, how="difference", make_valid=True)

            overlay_results[restriction] = overlay

        return overlay_results

    def _overlay_shapes_restriction_output(
        self,
        energy: str,
        scenario: Optional[str] = None,
        res_to_create: Optional[Union[str, List[str]]] = None,
        save_format: GeoVectorFormat = "shp",
    ) -> Dict[str, Path]:
        """Return output file paths for restriction shapefiles without performing I/O operations.

        Lightweight helper method that determines the expected output file paths for restriction
        shapefiles. Used by the pipeline system to resolve dependencies and validate outputs
        without reading or creating actual files.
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
        if res_to_create:
            validate_inputs(
                res_to_create,
                self.main.ls.key_list_restrictions,
                "res_to_create",
            )
        restrictions_list = (
            convert_string_to_list(res_to_create)
            if res_to_create
            else self.main.ls.key_list_restrictions
        )

        results: Dict[str, Path] = {}
        for restriction in restrictions_list:
            if res_to_create and restriction not in res_to_create:
                continue
            save_fn = self.main.paths.restrictions_out(
                energy,
                restriction,
                "overlay",
                scenario,
                file_format=save_format,
            )
            results[restriction] = save_fn

        return results

    @pipeline_step(
        output=lambda self, **kw: self._overlay_shapes_restriction_output(
            energy=kw.get("energy"),
            scenario=kw.get("scenario"),
            res_to_create=kw.get("res_to_create"),
            save_format=kw.get("save_format", "shp"),
        ),
        deps=["select_restrictions_shape"],
    )
    def overlay_shapes_restriction(
        self,
        energy: str,
        scenario: Optional[str] = None,
        res_to_create: Optional[Union[str, List[str]]] = None,
        save_format: GeoVectorFormat = "shp",
        save: bool = False,
        plotter: bool = False,
    ) -> Dict[str, Path]:
        """Create final restriction maps by applying spatial difference operations to remove overlapping areas.

        Performs hierarchical spatial overlay operations to ensure restriction areas don't overlap
        by subtracting higher-priority restrictions from lower-priority ones. The hierarchy is:
        technical exclusion > exclusion > restricted > free. For example, "free" areas have all
        exclusion, restricted, and technical exclusion zones removed to ensure clean boundaries
        between restriction categories.

        Keeps full attributes from base restriction shapes in overlay outputs.

        Parameters
        ----------
        energy : str
            Energy type, either "wind" or "pv"
        scenario : Optional[str], optional
            Scenario name for different restriction configurations (e.g., spatial planning
            scenarios), by default None
        res_to_create : Optional[Union[str, List[str]]], optional
            Specific restriction(s) to process - can be a single restriction name or list of
            names (e.g., "exc", "res", "free"). If None, processes all restrictions, by default None
        save : bool, optional
            Whether to save the overlayed shapefiles to disk, by default False
        plotter : bool, optional
            Whether to display plots of the overlayed restriction areas, by default False

        Returns
        -------
        Dict[str, Path]
            Dictionary mapping restriction names (keys) to their overlayed shapefile paths (values)

        Raises
        ------
        ValueError
            If an invalid restriction value is provided (not in "exc", "res", "free")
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
        if res_to_create:
            validate_inputs(
                res_to_create,
                self.main.ls.key_list_restrictions,
                "res_to_create",
            )
        restrictions_list = (
            convert_string_to_list(res_to_create)
            if res_to_create
            else self.main.ls.key_list_restrictions
        )

        overlay_layers = self._compute_overlay_layers(
            energy=energy,
            scenario=scenario,
            restrictions_list=restrictions_list,
            save_format=save_format,
        )
        results: Dict[str, Path] = {}
        for restriction in restrictions_list:
            save_fn = self.main.paths.restrictions_out(
                energy,
                restriction,
                "overlay",
                scenario,
                file_format=save_format,
            )
            plot_title = f"Overlayed shape for {energy} {restriction} in {self.main.region} (scenario: {scenario})"
            overlay = overlay_layers[restriction]
            if plotter:
                quick_plot("shape", overlay, plot_title)
            if save:
                self.main.paths.save_vector(overlay, save_fn, file_format=save_format)

            results[restriction] = save_fn

        return results

    def calculate_overlay_areas(
        self,
        energy: str,
        scenario: Optional[str] = None,
        res_to_create: Optional[Union[str, List[str]]] = None,
        save_format: GeoVectorFormat = "shp",
    ) -> pd.DataFrame:
        """Calculate unique areas for saved overlay files and their AOI coverage.

        Polygon overlaps within each file are dissolved before measuring, so shared
        regions are counted once. The technical exclusion mask (EXC) is included, and
        the "total" row is a union across it and all selected restriction files. Files
        are assumed to lie inside the AOI, so percentages use each union area directly.

        Parameters
        ----------
        energy : str
            Energy type, either "wind" or "pv".
        scenario : Optional[str], optional
            Scenario used to select overlay files, by default None.
        res_to_create : Optional[Union[str, List[str]]], optional
            Restriction type(s) to measure. If None, measures all restriction types.
            The corresponding overlay files must already exist.
        save_format : GeoVectorFormat, optional
            Vector format used to locate the overlay and AOI files, by default "shp".

        Returns
        -------
        pd.DataFrame
            Table indexed by layer, with `area_km2` and `aoi_percent` columns.
            The `technical_exclusion` row represents EXC.shp; the "total" row is
            the unique union of EXC and all selected restriction geometries.

        Raises
        ------
        FileNotFoundError
            If an overlay file, EXC file, or the AOI file does not exist.
        ValueError
            If a source file has no CRS, the configured area CRS is not projected,
            or the AOI has no measurable area.
        """
        start_time = time.perf_counter()
        overlay_paths = self._overlay_shapes_restriction_output(
            energy=energy,
            scenario=scenario,
            res_to_create=res_to_create,
            save_format=save_format,
        )

        area_crs = CRS.from_user_input(self.main.crs)
        if not area_crs.is_projected:
            raise ValueError(
                f"Area calculations require a projected CRS, got {area_crs}."
            )
        axis_info = area_crs.axis_info
        if not axis_info or axis_info[0].unit_conversion_factor is None:
            raise ValueError(f"Could not determine linear units for CRS {area_crs}.")
        unit_to_meters = axis_info[0].unit_conversion_factor

        aoi_path = self.main.paths.resolve_existing_vector_path(self.main.paths._aoi)
        if not aoi_path.is_file():
            raise FileNotFoundError(f"AOI file not found: {aoi_path}")
        aoi = gpd.read_file(aoi_path)
        if aoi.crs is None:
            raise ValueError(f"AOI file has no CRS: {aoi_path}")

        aoi_geometry = unary_union(aoi.to_crs(area_crs).geometry.dropna().tolist())
        aoi_area = aoi_geometry.area
        if aoi_area <= 0:
            raise ValueError(f"AOI has no measurable area: {aoi_path}")

        def area_km2(geometry: BaseGeometry) -> float:
            return geometry.area * unit_to_meters**2 / 1_000_000

        def summarize_area(geometry: BaseGeometry) -> Dict[str, float]:
            return {
                "area_km2": area_km2(geometry),
                "aoi_percent": geometry.area / aoi_area * 100,
            }

        texc_path = self.main.paths.resolve_existing_vector_path(
            self.main.paths.lq_out("EXC", file_format=save_format)
        )
        if not texc_path.is_file():
            raise FileNotFoundError(f"Technical exclusion file not found: {texc_path}")
        texc = gpd.read_file(texc_path)
        if texc.crs is None:
            raise ValueError(f"Technical exclusion file has no CRS: {texc_path}")
        texc_geometry = unary_union(texc.to_crs(area_crs).geometry.dropna().tolist())

        result_rows: Dict[str, Dict[str, float]] = {}
        overlay_geometries: List[BaseGeometry] = [texc_geometry]
        result_rows["technical_exclusion"] = summarize_area(texc_geometry)

        for restriction, overlay_path in overlay_paths.items():
            resolved_path = self.main.paths.resolve_existing_vector_path(overlay_path)
            if not resolved_path.is_file():
                raise FileNotFoundError(
                    f"Overlay restriction file not found: {resolved_path}. "
                    "Create it with overlay_shapes_restriction(save=True) first."
                )
            overlay = gpd.read_file(resolved_path)
            if overlay.crs is None:
                raise ValueError(
                    f"Overlay restriction file has no CRS: {resolved_path}"
                )

            overlay_geometry = unary_union(
                overlay.to_crs(area_crs).geometry.dropna().tolist()
            )
            overlay_geometries.append(overlay_geometry)
            result_rows[restriction] = summarize_area(overlay_geometry)

        total_geometry = unary_union(overlay_geometries)
        result_rows["total"] = summarize_area(total_geometry)

        result = pd.DataFrame.from_dict(result_rows, orient="index").rename_axis(
            "restriction"
        )
        elapsed_time = time.perf_counter() - start_time
        scenario_label = f", scenario={scenario}" if scenario else ""
        print(f"Overlay area results for {self.main.region}, {energy}{scenario_label}:")
        print(result.to_string())
        print(
            f"Overlay area calculation for {energy} in {self.main.region} completed in {elapsed_time:.2f} seconds."
        )
        return result

    def _merge_full_restriction_output(
        self,
        energy: str,
        scenario: Optional[str] = None,
        save_format: GeoVectorFormat = "shp",
        **kwargs,
    ) -> Path:
        """Return output file paths for restriction shapefiles without performing I/O operations.

        Lightweight helper method that determines the expected output file paths for restriction
        shapefiles. Used by the pipeline system to resolve dependencies and validate outputs
        without reading or creating actual files.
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
        save_fn = self.main.paths.restrictions_out(
            energy,
            "merged",
            "merged",
            scenario,
            file_format=save_format,
        )
        return save_fn

    @pipeline_step(
        output=lambda self, **kw: self._merge_full_restriction_output(**kw),
        deps=["overlay_shapes_restriction"],
    )
    def merge_full_restriction_map(
        self,
        energy: str,
        scenario: Optional[str] = None,
        save_format: GeoVectorFormat = "shp",
        save: bool = False,
        plotter: bool = False,
    ) -> Path:
        """Merge all restriction types into a single comprehensive restriction map.

        Combines all overlayed restriction shapefiles (exclusion, restricted, and free areas)
        into a unified GeoDataFrame with a "status" attribute indicating the restriction type
        for each polygon. This creates a complete spatial dataset showing all development
        restrictions across the study area in one file.

        Parameters
        ----------
        energy : str
            Energy type, either "wind" or "pv"
        scenario : Optional[str], optional
            Scenario name for different restriction configurations (e.g., spatial planning
            scenarios), by default None
        save : bool, optional
            Whether to save the merged restriction map to disk, by default False
        plotter : bool, optional
            Whether to display a color-coded plot of the complete restriction map, by default False

        Returns
        -------
        Path
            Path to the output merged restriction shapefile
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
        save_fn = self.main.paths.restrictions_out(
            energy,
            "merged",
            "merged",
            scenario,
            file_format=save_format,
        )
        plot_title = (
            f"Restriction map for {energy} in {self.main.region} (scenario: {scenario})"
        )

        restrictions_list = self.main.ls.key_list_restrictions

        # Get all overlays at once
        overlays = self._overlay_shapes_restriction_output(
            energy,
            scenario,
            save_format=save_format,
        )

        shp_list = []
        merged_crs = None
        for restriction in restrictions_list:
            shape_fp = overlays[restriction]
            shp = gpd.read_file(self.main.paths.resolve_existing_vector_path(shape_fp))
            if merged_crs is None:
                merged_crs = shp.crs
            elif shp.crs is not None and shp.crs != merged_crs:
                shp = shp.to_crs(merged_crs)
            elif shp.crs is None and merged_crs is not None:
                shp = shp.set_crs(merged_crs, allow_override=True)
            shp["status"] = restriction
            shp_list.append(shp)
        # Ensure the merged object is a GeoDataFrame, not a Series
        shp_restrictions_merged = gpd.GeoDataFrame(
            pd.concat(shp_list, ignore_index=True), geometry="geometry", crs=merged_crs
        )
        if plotter:
            quick_plot(
                "shape",
                shp_restrictions_merged,
                plot_title,
                color_shape=True,
                texc_file=str(
                    self.main.paths.resolve_existing_vector_path(
                        self.main.paths.lq_out("EXC", file_format=save_format)
                    )
                ),
            )
        if save:
            self.main.paths.save_vector(
                shp_restrictions_merged, save_fn, file_format=save_format
            )

        return save_fn

    @pipeline_step(
        output={
            "centroids": lambda self, **kw: self.main.paths.pv_centroids_points_out(
                scenario=kw.get("scenario"),
                file_format=kw.get("save_format", "shp"),
            ),
            "filtered": lambda self, **kw: self.main.paths.pv_centroids_filtered_out(
                scenario=kw.get("scenario"),
                file_format=kw.get("save_format", "shp"),
            ),
        },
        deps=[
            {
                "name": "overlay_shapes_restriction",
                "args": {
                    "energy": "pv",
                    "res_to_create": "free",
                },
            }
        ],
    )
    def create_pv_centroids(
        self,
        scenario: Optional[str] = None,
        save_format: GeoVectorFormat = "shp",
        save: bool = False,
        plotter: bool = False,
    ) -> Dict[str, Path]:
        """Generate centroid points for suitable PV development areas filtered by minimum size requirements.

        Processes PV free areas by exploding multi-part geometries into individual polygons,
        filtering for areas larger than 1 hectare (10,000 m²) - the minimum viable size for
        a PV plant, and creating representative centroid points for each polygon.
        Uses representative_point() method to ensure centroid point is inside actual polygon boundaries, avoiding holes.
        Returns both the centroid point locations and the filtered polygon areas with their coordinates.

        Parameters
        ----------
        scenario : Optional[str], optional
            Scenario name for different restriction configurations (e.g., spatial planning
            scenarios), by default None
        save : bool, optional
            Whether to save the centroid points and filtered areas to disk, by default False
        plotter : bool, optional
            Whether to display plots of the centroids and filtered areas, by default False

        Returns
        -------
        Dict[str, Path]
            Dictionary with keys "centroids" (point shapefile paths) and "filtered" (polygon
            shapefile paths with area and coordinate attributes)
        """
        if scenario:
            validate_inputs(
                scenario,
                scenarios,
                "scenario",
            )

        save_fn_centroid = self.main.paths.pv_centroids_points_out(
            scenario,
            file_format=save_format,
        )
        save_fn_filtered = self.main.paths.pv_centroids_filtered_out(
            scenario,
            file_format=save_format,
        )

        # load shapefile
        shape_fp = self.main.paths._pv_free_overlay(
            scenario,
            file_format=save_format,
        )
        shp = gpd.read_file(self.main.paths.resolve_existing_vector_path(shape_fp))
        # explode shapefile to get unique polygons again
        shp_exploded = shp.explode(index_parts=False).reset_index(drop=True)
        shp_exploded["area"] = shp_exploded.geometry.area

        # filter the polygons for area greater than 1ha (minimum size for one pv plant)
        shp_filtered = shp_exploded[shp_exploded["area"] > 10000].copy()
        shp_filtered["centroid"] = (
            shp_filtered.geometry.representative_point()
        )  # representative_point(): Always finds a point that lies within the polygon’s actual boundaries, avoiding holes.
        shp_filtered["lon_centroid"] = shp_filtered["centroid"].x
        shp_filtered["lat_centroid"] = shp_filtered["centroid"].y

        centroids_gdf = shp_filtered[["centroid"]].set_geometry("centroid")

        if plotter:
            quick_plot("shape", centroids_gdf, "pv free centroids")
            quick_plot("shape", shp_filtered, "pv free filtered areas")
        if save:
            shp_filtered = shp_filtered.drop(columns=["centroid"])
            self.main.paths.save_vector(
                centroids_gdf, save_fn_centroid, file_format=save_format
            )
            self.main.paths.save_vector(
                shp_filtered, save_fn_filtered, file_format=save_format
            )

        results = {"centroids": save_fn_centroid, "filtered": save_fn_filtered}

        return results
