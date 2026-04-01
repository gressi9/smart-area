# modules/restrictions.py

from pathlib import Path
import geopandas as gpd

from typing import Dict, List, TYPE_CHECKING, Optional, Union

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

    def _load_texc_mask(
        self,
        save_format: GeoVectorFormat,
    ) -> gpd.GeoDataFrame:
        """Load technical exclusion mask for overlay subtraction."""

        texc_source_fp = self.main.paths.resolve_existing_vector_path(
            self.main.paths.lq_out("EXC", file_format=save_format)
        )
        texc_source = gpd.read_file(texc_source_fp)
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
            base_shapes[restriction] = gpd.read_file(
                self.main.paths.resolve_existing_vector_path(base_fp)
            )

        dissolved_shapes = {
            key: value.dissolve()[["geometry"]] for key, value in base_shapes.items()
        }

        overlay_results: Dict[str, gpd.GeoDataFrame] = {}
        for restriction in restrictions_list:
            overlay = base_shapes[restriction].copy()

            if restriction == "exc":
                subtraction_layers = [texc_shp]
            elif restriction == "res":
                subtraction_layers = [dissolved_shapes["exc"], texc_shp]
            elif restriction == "free":
                subtraction_layers = [
                    dissolved_shapes["res"],
                    dissolved_shapes["exc"],
                    texc_shp,
                ]
            else:
                raise ValueError(f"Invalid restriction value: {restriction}")

            for layer in subtraction_layers:
                if overlay.crs is not None and overlay.crs != layer.crs:
                    layer = layer.to_crs(overlay.crs)
                overlay = overlay.overlay(layer, how="difference")

            overlay = overlay[
                ~overlay.geometry.is_empty & overlay.geometry.notnull()
            ].copy()
            overlay_results[restriction] = overlay

        return overlay_results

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
        output=lambda self, **kw: self._select_restrictions_shape_output(**kw),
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

            area_codes_restriction = self.main.ls.get_area_codes_restriction(
                scenario=scenario
            )
            restriction_ac_list = area_codes_restriction[energy][restriction]
            shp_lq = gpd.read_file(
                self.main.paths.resolve_existing_vector_path(
                    self.main.paths.lq_full_out(file_format=save_format)
                )
            )
            selected_shp = shp_lq[shp_lq["AREA_CODE"].isin(restriction_ac_list)]
            if plotter:
                quick_plot("shape", selected_shp, plot_title)
            if save:
                self.main.paths.save_vector(
                    selected_shp, save_fn, file_format=save_format
                )

            results[restriction] = save_fn

        return results

    def _dissolve_shp_output(
        self,
        energy: str,
        scenario: Optional[str] = None,
        res_to_create: Optional[Union[str, List[str]]] = None,
        save_format: GeoVectorFormat = "shp",
    ) -> Dict[str, Path]:
        """Return output file paths for restriction shapefiles without performing I/O operations.

        Lightweight helper method that determines the expected output file paths for dissolved restriction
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
                "dissolved",
                scenario,
                file_format=save_format,
            )
            results[restriction] = save_fn

        return results

    @pipeline_step(
        output=lambda self, **kw: self._dissolve_shp_output(**kw),
        deps=["select_restrictions_shape"],
    )
    def dissolve_shp(
        self,
        energy: str,
        scenario: Optional[str] = None,
        res_to_create: Optional[Union[str, List[str]]] = None,
        save_format: GeoVectorFormat = "shp",
        save: bool = False,
        plotter: bool = False,
    ) -> Dict[str, Path]:
        """Dissolve restriction area shapefiles into unified geometries for each restriction type.

        Reads base restriction shapefiles (exclusion, restricted, or free areas) and merges
        all individual geometries within each restriction type into single continuous polygons.
        This simplifies the geometries for efficient spatial operations and creates cleaner
        map boundaries.

        Parameters
        ----------
        energy : str
            Energy type, either "wind" or "pv"
        scenario : Optional[str], optional
            Scenario name for different restriction configurations (e.g., spatial planning
            scenarios), by default None
        res_to_create : Optional[Union[str, List[str]]], optional
            Specific restriction(s) to dissolve - can be a single restriction name or list of
            names (e.g., "exc", "res", "free"). If None, dissolves all restrictions, by default None
        save : bool, optional
            Whether to save the dissolved shapefiles to disk, by default False
        plotter : bool, optional
            Whether to display plots of the dissolved restriction areas, by default False

        Returns
        -------
        Dict[str, Path]
            Dictionary mapping restriction names (keys) to their dissolved shapefile paths (values)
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
                "dissolved",
                scenario,
                file_format=save_format,
            )
            plot_title = f"Dissolved shape for {energy} {restriction} in {self.main.region} (scenario: {scenario})"

            shp_path = self.main.paths.restrictions_out(
                energy,
                restriction,
                "base",
                scenario,
                file_format=save_format,
            )
            shp = gpd.read_file(self.main.paths.resolve_existing_vector_path(shp_path))
            shp_dissolved = shp.dissolve()  # dissolve all geometries into a single one
            if plotter:
                quick_plot("shape", shp_dissolved, plot_title)
            if save:
                self.main.paths.save_vector(
                    shp_dissolved[["geometry"]], save_fn, file_format=save_format
                )

            results[restriction] = save_fn

        return results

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
        output=lambda self, **kw: self._overlay_shapes_restriction_output(**kw),
        deps=["dissolve_shp", "dissolve_texc"],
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
