# modules/restrictions.py

from pathlib import Path
import geopandas as gpd
from shapely.geometry import box, MultiPolygon

from typing import Any, Dict, List, TYPE_CHECKING, Optional, Union, cast

import pandas as pd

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

    def _make_valid_geometries(self, gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
        """Repair invalid geometries while preserving all non-geometry attributes."""
        repaired = gdf.copy()
        geometries = list(repaired.geometry)
        has_invalid = False
        for geom in geometries:
            if geom is not None and hasattr(geom, "is_valid") and not geom.is_valid:
                has_invalid = True
                break

        if has_invalid:
            try:
                from shapely import make_valid as shapely_make_valid
            except ImportError:
                from shapely.validation import make_valid as shapely_make_valid

            fixed_geometries = []
            for geom in geometries:
                if geom is None:
                    fixed_geometries.append(None)
                elif hasattr(geom, "is_valid") and not geom.is_valid:
                    fixed_geometries.append(shapely_make_valid(cast(Any, geom)))
                else:
                    fixed_geometries.append(geom)

            repaired = repaired.set_geometry(
                gpd.GeoSeries(
                    cast(Any, fixed_geometries),
                    index=repaired.index,
                    crs=repaired.crs,
                )
            )

        repaired = repaired[
            ~repaired.geometry.is_empty & repaired.geometry.notnull()
        ].copy()
        return repaired

    def _prefilter_by_bounds(
        self, source: gpd.GeoDataFrame, mask: gpd.GeoDataFrame
    ) -> gpd.GeoDataFrame:
        """Return only mask geometries intersecting source bounds to reduce overlay load."""
        if source.empty or mask.empty:
            return mask

        minx, miny, maxx, maxy = source.total_bounds
        if minx >= maxx or miny >= maxy:
            return mask

        bbox = box(minx, miny, maxx, maxy)
        hit_idx = mask.sindex.query(bbox, predicate="intersects")
        if len(hit_idx) == 0:
            return mask.iloc[0:0].copy()
        return mask.iloc[hit_idx].copy()

    def _to_polygonal_geometry(self, geom):
        """Convert geometry to polygonal geometry or return None if not polygonal."""
        if geom is None or geom.is_empty:
            return None

        geom_type = geom.geom_type
        if geom_type in ("Polygon", "MultiPolygon"):
            return geom

        if geom_type == "GeometryCollection":
            polys = []
            for part in geom.geoms:
                if part.is_empty:
                    continue
                if part.geom_type == "Polygon":
                    polys.append(part)
                elif part.geom_type == "MultiPolygon":
                    polys.extend(list(part.geoms))

            if not polys:
                return None
            if len(polys) == 1:
                return polys[0]
            return MultiPolygon(polys)

        return None

    def _ensure_polygonal_gdf(self, gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
        """Keep only polygonal geometries to match shapefile POLYGON layer constraints."""
        polygonal = gdf.copy()
        polygonal = polygonal.set_geometry(
            gpd.GeoSeries(
                cast(
                    Any,
                    [self._to_polygonal_geometry(geom) for geom in polygonal.geometry],
                ),
                index=polygonal.index,
                crs=polygonal.crs,
            )
        )
        polygonal = polygonal[
            polygonal.geometry.notnull() & ~polygonal.geometry.is_empty
        ].copy()
        return polygonal

    def _get_cached_clean_layer(
        self, cache_key: tuple[str, str], loader
    ) -> gpd.GeoDataFrame:
        """Load, clean, cache, and return a GeoDataFrame copy for overlay use."""
        cached = self._overlay_cache.get(cache_key)
        if cached is not None:
            return cached.copy()

        layer = loader()
        cleaned = self._ensure_polygonal_gdf(self._make_valid_geometries(layer))
        self._overlay_cache[cache_key] = cleaned
        return cleaned.copy()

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
        shp_lq = self._make_valid_geometries(shp_lq)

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

            restriction_ac_list = area_codes_restriction[energy][restriction]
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

        texc_source = self._get_cached_clean_layer(cache_key, _load_texc)
        return texc_source.dissolve()[["geometry"]]

    def _compute_overlay_layers(
        self,
        energy: str,
        scenario: Optional[str],
        restrictions_list: List[str],
        save_format: GeoVectorFormat,
    ) -> Dict[str, gpd.GeoDataFrame]:
        """Compute overlayed restriction layers in memory."""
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

            base_shapes[restriction] = self._get_cached_clean_layer(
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
                layer = self._prefilter_by_bounds(overlay, layer)
                if layer.empty:
                    continue

                # Union mask once, then apply vectorized difference to preserve attributes.
                try:
                    mask_geometry = layer.geometry.union_all()
                except AttributeError:
                    mask_geometry = layer.unary_union

                if mask_geometry is None or mask_geometry.is_empty:
                    continue

                overlay = overlay.set_geometry(
                    overlay.geometry.difference(mask_geometry)
                )
                overlay = self._ensure_polygonal_gdf(overlay)
                if overlay.empty:
                    break

            overlay = overlay[
                ~overlay.geometry.is_empty & overlay.geometry.notnull()
            ].copy()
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
        for restriction in restrictions_list:
            shape_fp = overlays[restriction]
            shp = gpd.read_file(self.main.paths.resolve_existing_vector_path(shape_fp))
            shp["status"] = restriction
            shp_list.append(shp)
        # Ensure the merged object is a GeoDataFrame, not a Series
        shp_restrictions_merged = gpd.GeoDataFrame(
            pd.concat(shp_list), geometry="geometry", crs=self.main.crs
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
