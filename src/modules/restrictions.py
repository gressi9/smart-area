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

from pipeline import pipeline_step


class Restrictions:
    def __init__(self, main: "Main"):
        self.main = main

    def read_shape_lq(self) -> gpd.GeoDataFrame:
        return gpd.read_file(self.main.paths.lq_full_out())

    def _select_restrictions_shape_output(
        self,
        energy: str,
        scenario: Optional[str] = None,
        res_to_create: Optional[Union[str, List[str]]] = None,
        **kwargs,
    ) -> Dict[str, Path]:
        """
        Lightweight helper that returns the same output dict (mapping restriction -> shapefile path)
        as select_restrictions_shape, without reading or creating files.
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
                energy, restriction, "base", scenario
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
        save: bool = False,
        plotter: bool = False,
    ) -> Dict[str, Path]:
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
                energy, restriction, "base", scenario
            )
            plot_title = f"Shape for {energy} {restriction} in {self.main.region} (scenario: {scenario})"

            area_codes_restriction = self.main.ls.get_area_codes_restriction(
                scenario=scenario
            )
            restriction_ac_list = area_codes_restriction[energy][restriction]
            shp_lq = self.read_shape_lq()
            selected_shp = shp_lq[shp_lq["AREA_CODE"].isin(restriction_ac_list)]
            if plotter:
                quick_plot("shape", selected_shp, plot_title)
            if save:
                selected_shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")

            results[restriction] = save_fn

        return results

    @pipeline_step(
        output=lambda self: self.main.paths.exc_dissolved_out(),
        deps=[{"name": "ls.create_lq", "args": {"lq_to_create": "EXC"}}],
    )
    def dissolve_texc(
        self,
        save: bool = False,
    ) -> Path:
        save_fn = self.main.paths.exc_dissolved_out()
        shp = self.main.paths._exc_path
        shp_texc = gpd.read_file(shp)
        shp_texc_dissolved = shp_texc.dissolve()[["geometry"]]

        shp_texc_dissolved["status"] = "technical exclusion"

        if save:
            shp_texc_dissolved.to_file(save_fn, driver="ESRI Shapefile", mode="w")

        return save_fn

    def _dissolve_shp_output(
        self,
        energy: str,
        scenario: Optional[str] = None,
        res_to_create: Optional[Union[str, List[str]]] = None,
        **kwargs,
    ) -> Dict[str, Path]:
        """
        Lightweight helper that returns the same output dict (mapping restriction -> dissolved shapefile path)
        as dissolve_shp, without reading or creating files.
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
                energy, restriction, "dissolved", scenario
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
        save: bool = False,
        plotter: bool = False,
    ) -> Dict[str, Path]:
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
                energy, restriction, "dissolved", scenario
            )
            plot_title = f"Dissolved shape for {energy} {restriction} in {self.main.region} (scenario: {scenario})"

            shp_path = self.main.paths.restrictions_out(
                energy, restriction, "dissolved", scenario
            )
            shp = gpd.read_file(shp_path)
            shp_dissolved = shp.dissolve()  # dissolve all geometries into a single one
            if plotter:
                quick_plot("shape", shp_dissolved, plot_title)
            if save:
                shp_dissolved[["geometry"]].to_file(
                    save_fn, driver="ESRI Shapefile", mode="w"
                )

            results[restriction] = save_fn

        return results

    def _overlay_shapes_restriction_output(
        self,
        energy: str,
        scenario: Optional[str] = None,
        res_to_create: Optional[Union[str, List[str]]] = None,
        **kwargs,
    ) -> Dict[str, Path]:
        """
        Lightweight helper that returns the same output dict (mapping restriction -> shapefile path)
        as overlay_shapes_restriction, without reading or creating files.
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
                energy, restriction, "overlay", scenario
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
        save: bool = False,
        plotter: bool = False,
    ) -> Dict[str, Path]:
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

        scenario_suffix = f"_scenario_{scenario}" if scenario else ""

        texc_fp = self.main.paths.exc_dissolved_out()
        texc_shp = gpd.read_file(texc_fp)

        shape_fps = self._dissolve_shp_output(energy, scenario, res_to_create)

        # Determine minimal set of dissolved shapes to load for the requested restrictions
        needed = set()
        for r in restrictions_list:
            if res_to_create and r not in res_to_create:
                continue
            if r == "exc":
                needed.update(["exc"])
            elif r == "res":
                needed.update(["res", "exc"])
            elif r == "free":
                needed.update(["free", "res", "exc"])
            else:
                raise ValueError(f"Invalid restriction value: {r}")

        # Read each required dissolved shapefile once and reuse
        dissolved_shapes: Dict[str, gpd.GeoDataFrame] = {}
        for k in needed:
            fp = shape_fps.get(k)
            if fp is None:
                raise FileNotFoundError(
                    f"Expected dissolved shape path for '{k}' not found"
                )
            dissolved_shapes[k] = gpd.read_file(fp)
        results: Dict[str, Path] = {}
        for restriction in restrictions_list:
            if res_to_create and restriction not in res_to_create:
                continue
            save_fn = self.main.paths.restrictions_out(
                energy, restriction, "overlay", scenario
            )
            plot_title = f"Overlayed shape for {energy} {restriction} in {self.main.region} (scenario: {scenario})"

            if restriction == "exc":
                layers_dict = {"exc": [dissolved_shapes["exc"], texc_shp]}
            elif restriction == "res":
                layers_dict = {
                    "res": [dissolved_shapes["res"], dissolved_shapes["exc"], texc_shp],
                }
            elif restriction == "free":
                layers_dict = {
                    "free": [
                        dissolved_shapes["free"],
                        dissolved_shapes["res"],
                        dissolved_shapes["exc"],
                        texc_shp,
                    ],
                }

            # overlay shapefiles
            overlay = layers_dict[restriction][0]
            for layer in layers_dict[restriction][1:]:
                overlay = overlay.overlay(layer, how="difference")
            if plotter:
                quick_plot("shape", overlay, plot_title)
            if save:
                overlay.to_file(save_fn, driver="ESRI Shapefile", mode="w")

            results[restriction] = save_fn

        return results

    def _merge_full_restriction_output(
        self,
        energy: str,
        scenario: Optional[str] = None,
        **kwargs,
    ) -> Path:
        """Return expected path for merge_full_restriction_map without IO."""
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
        scenario_suffix = f"_scenario_{scenario}" if scenario else ""
        save_fn = self.main.paths.restrictions_out(energy, "merged", "merged", scenario)
        return save_fn

    @pipeline_step(
        output=lambda self, **kw: self._merge_full_restriction_output(**kw),
        deps=["overlay_shapes_restriction"],
    )
    def merge_full_restriction_map(
        self,
        energy: str,
        scenario: Optional[str] = None,
        save: bool = False,
        plotter: bool = False,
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
        scenario_suffix = f"_scenario_{scenario}" if scenario else ""
        save_fn = self.main.paths.restrictions_out(energy, "merged", "merged", scenario)
        plot_title = (
            f"Restriction map for {energy} in {self.main.region} (scenario: {scenario})"
        )

        restrictions_list = self.main.ls.key_list_restrictions

        # Get all overlays at once
        overlays = self._overlay_shapes_restriction_output(
            energy,
            scenario,
        )

        shp_list = []
        for restriction in restrictions_list:
            shape_fp = overlays[restriction]
            shp = gpd.read_file(shape_fp)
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
                texc_file=f"{self.main.outpaths['lq']}EXC.shp",
            )
        if save:
            shp_restrictions_merged.to_file(save_fn, driver="ESRI Shapefile", mode="w")

        return save_fn

    @pipeline_step(
        output={
            "centroids": lambda self, scenario=None, **kwargs: self.main.paths.pv_centroids_points_out(
                f"_scenario_{scenario}" if scenario else "",
            ),
            "filtered": lambda self, scenario=None, **kwargs: self.main.paths.pv_centroids_filtered_out(
                f"_scenario_{scenario}" if scenario else "",
            ),
        },
        deps=[
            {
                "name": "overlay_shapes_restriction",
                "args": {"res_to_create": "free"},
            }
        ],
    )
    def create_pv_centroids(
        self,
        scenario: Optional[str] = None,
        save: bool = False,
        plotter: bool = False,
    ) -> Dict[str, Path]:
        if scenario:
            validate_inputs(
                scenario,
                scenarios,
                "scenario",
            )

        scenario_suffix = f"_scenario_{scenario}" if scenario else ""

        save_fn_centroid = self.main.paths.pv_centroids_points_out(scenario_suffix)
        save_fn_filtered = self.main.paths.pv_centroids_filtered_out(scenario_suffix)

        # load shapefile
        shape_fp = self.main.paths._pv_free_overlay(scenario_suffix)
        shp = gpd.read_file(shape_fp)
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
            centroids_gdf.to_file(save_fn_centroid, driver="ESRI Shapefile", mode="w")
            shp_filtered.to_file(save_fn_filtered, driver="ESRI Shapefile", mode="w")

        results = {"centroids": save_fn_centroid, "filtered": save_fn_filtered}

        return results
