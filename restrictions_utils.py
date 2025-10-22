# restrictions_utils.py

import os
import time
import geopandas as gpd


from typing import Dict, List, Literal, TYPE_CHECKING, Optional, Tuple, Union

import pandas as pd

if TYPE_CHECKING:
    from main import Main


# import custom utility functions
from utils import (
    check_existing_directory,
    overwrite_check,
    quick_plot,
    validate_inputs,
)


class RestrictionsUtils:
    def __init__(self, main: "Main"):
        self.main = main
        self.valid_levels = ["base", "dissolved", "overlay", "full"]
        self.valid_restrictions = ["exc", "res", "free", "merged"]

    def read_shape_lq(self) -> gpd.GeoDataFrame:
        return gpd.read_file(f"{self.main.outpaths['full']}LQ.shp")

    def select_restrictions_shape(
        self,
        energy: str,
        scenario: Optional[str],
        restrictions: Union[str, List[str]],
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> Dict[str, gpd.GeoDataFrame]:
        validate_inputs(
            input_value=energy,
            valid_options=self.main.energy,
            input_name="energy",
        )
        validate_inputs(
            input_value=restrictions,
            valid_options=self.main.landscape_services.key_list_restrictions,
            input_name="restrictions",
        )

        restriction_shapes = {}
        for restriction in restrictions:
            if scenario:
                save_fn = f"{self.main.outpaths['restriction']}shapes/{self.main.short}_{energy}_{restriction}_base_scenario_{scenario}.shp"
            else:
                save_fn = f"{self.main.outpaths['restriction']}shapes/{self.main.short}_{energy}_{restriction}_base.shp"
            plot_title = f"Shape for {energy} {restriction} in {self.main.region}"
            if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                shp = gpd.read_file(save_fn)
                if plotter:
                    quick_plot("shape", shp, plot_title)
                restriction_shapes[restriction] = shp
                continue

            # actually creating file from here
            start_time = time.perf_counter()
            area_codes_restriction = (
                self.main.landscape_services.get_area_codes_restriction(
                    scenario=scenario
                )
            )
            print(area_codes_restriction)
            restriction_ac_list = area_codes_restriction[energy][restriction]
            shp_lq = self.read_shape_lq()
            selected_shp = shp_lq[shp_lq["AREA_CODE"].isin(restriction_ac_list)]

            if save:
                check_existing_directory(save_fn)
                selected_shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")

            print(
                f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
            )
            restriction_shapes[restriction] = selected_shp

        return restriction_shapes

    def dissolve_texc(
        self,
        save: bool = False,
        silent: bool = True,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> gpd.GeoDataFrame:
        save_fn = f"{self.main.outpaths['lq']}EXC_dissolved.shp"
        if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
            shp_texc = gpd.read_file(save_fn)
            return shp_texc

        start_time = time.perf_counter()
        shp_texc = gpd.read_file(f"{self.main.outpaths['lq']}EXC.shp").dissolve()[
            ["geometry"]
        ]
        shp_texc["status"] = "technical exclusion"

        if save:
            check_existing_directory(save_fn)
            shp_texc.to_file(save_fn, driver="ESRI Shapefile", mode="w")

        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return shp_texc

    def dissolve_shp(
        self,
        energy: str,
        scenario: Optional[str],
        restrictions: Union[str, List[str]],
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> Dict[str, gpd.GeoSeries]:
        validate_inputs(
            input_value=energy,
            valid_options=self.main.energy,
            input_name="energy",
        )
        validate_inputs(
            input_value=restrictions,
            valid_options=self.main.landscape_services.key_list_restrictions,
            input_name="restrictions",
        )

        dissolved_shapes = {}
        for restriction in restrictions:
            if scenario:
                save_fn = f"{self.main.outpaths['restriction']}shapes/{self.main.short}_{energy}_{restriction}_dissolved_scenario_{scenario}.shp"
            else:
                save_fn = f"{self.main.outpaths['restriction']}shapes/{self.main.short}_{energy}_{restriction}_dissolved.shp"
            plot_title = (
                f"Dissolved shape for {energy} {restriction} in {self.main.region}"
            )
            if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                shp = gpd.read_file(save_fn)
                if plotter:
                    quick_plot("shape", shp, plot_title)
                dissolved_shapes[restriction] = shp
                continue

            # actually creating file from here
            start_time = time.perf_counter()
            shp = self.select_restrictions_shape(
                energy,
                scenario,
                restriction,
                save=True,
                plotter=False,
                silent=True,
                overwrite=overwrite_all,
                overwrite_all=overwrite_all,
            )[restriction]
            shp_dissolved = shp.dissolve()
            if plotter:
                quick_plot(
                    "shape",
                    shp_dissolved,
                    f"Dissolved shape for {energy} {restriction} in {self.main.region}",
                )
            if save:
                check_existing_directory(save_fn)
                shp_dissolved[["geometry"]].to_file(
                    save_fn, driver="ESRI Shapefile", mode="w"
                )
            print(
                f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
            )

            dissolved_shapes[restriction] = shp_dissolved[["geometry"]]

        return dissolved_shapes

    def overlay_shapes_restriction(
        self,
        energy: str,
        scenario: Optional[str],
        restrictions: Optional[Union[str, List[str]]] = None,
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> Union[gpd.GeoSeries, Dict[str, gpd.GeoSeries]]:
        if not restrictions:
            restrictions = ["exc", "res", "free"]
        validate_inputs(
            input_value=energy,
            valid_options=self.main.energy,
            input_name="energy",
        )
        validate_inputs(
            input_value=restrictions,
            valid_options=self.main.landscape_services.key_list_restrictions,
            input_name="restrictions",
        )
        overlays = {}
        dissolved_shapes = self.dissolve_shp(
            energy,
            scenario,
            restrictions,
            save=True,
            plotter=False,
            silent=True,
            overwrite=overwrite_all,
            overwrite_all=overwrite_all,
        )
        texc = f"{self.main.outpaths['lq']}EXC_dissolved.shp"
        if not os.path.exists(texc):
            self.dissolve_texc(
                save=True,
                silent=True,
                overwrite=overwrite_all,
                overwrite_all=overwrite_all,
            )
        texc_shp = gpd.read_file(texc)

        for restriction in restrictions:
            if scenario:
                save_fn = f"{self.main.outpaths['restriction']}shapes/{self.main.short}_{energy}_{restriction}_overlay_scenario_{scenario}.shp"
            else:
                save_fn = f"{self.main.outpaths['restriction']}shapes/{self.main.short}_{energy}_{restriction}_overlay.shp"
            plot_title = (
                f"Overlayed shape for {energy} {restriction} in {self.main.region}"
            )
            if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                shp = gpd.read_file(save_fn)
                if plotter:
                    quick_plot("shape", shp, plot_title)
                overlays[restriction] = shp
                continue

            # actually creating file from here
            start_time = time.perf_counter()

            if restriction == "exc":
                layers_dict = {
                    "exc": [
                        dissolved_shapes["exc"],
                        texc_shp,
                    ],
                }
            elif restriction == "res":
                layers_dict = {
                    "res": [
                        dissolved_shapes["res"],
                        dissolved_shapes["exc"],
                        texc_shp,
                    ],
                }
            elif restriction == "free":
                layers_dict = {
                    "free": [
                        dissolved_shapes["free"],
                        dissolved_shapes["exc"],
                        dissolved_shapes["res"],
                        texc_shp,
                    ],
                }
            else:
                raise ValueError(f"Invalid restriction value: {restriction}")

            # overlay shapefiles
            overlay = layers_dict[restriction][0]
            for layer in layers_dict[restriction][1:]:
                overlay = overlay.overlay(layer, how="difference")
            if plotter:
                quick_plot("shape", overlay, plot_title)
            if save:
                check_existing_directory(save_fn)
                overlay.to_file(save_fn, driver="ESRI Shapefile", mode="w")
            print(
                f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
            )

            overlays[restriction] = overlay

        if len(overlays) == 1:
            only_key = next(iter(overlays))
            return overlays[only_key]
        return overlays

    def merge_full_restriction_map(
        self,
        energy: str,
        scenario: Optional[str] = None,
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> gpd.GeoDataFrame:
        validate_inputs(
            input_value=energy, valid_options=self.main.energy, input_name="energy"
        )
        if scenario:
            save_fn = f"{self.main.outpaths['restriction']}shapes/{self.main.short}_{energy}_merged_full_scenario_{scenario}.shp"
        else:
            save_fn = f"{self.main.outpaths['restriction']}shapes/{self.main.short}_{energy}_merged_full.shp"
        check_existing_directory(save_fn)
        plot_title = f"Restriction map for {energy} in {self.main.region}"
        if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
            shp = gpd.read_file(save_fn)
            if plotter:
                quick_plot(
                    "shape",
                    shp,
                    plot_title,
                    color_shape=True,
                    texc_file=f"{self.main.outpaths['lq']}EXC.shp",
                )
            return shp

        # actually creating file from here
        start_time = time.perf_counter()
        restrictions = {
            "exc": "exc",
            "res": "res",
            "free": "free",
        }

        # Get all overlays at once
        overlays = self.overlay_shapes_restriction(
            energy,
            scenario,
            restrictions=list(restrictions.keys()),
            save=True,
            plotter=False,
            silent=True,
            overwrite=overwrite_all,
            overwrite_all=overwrite_all,
        )
        shp_list = []
        for restriction, status in restrictions.items():
            shp = overlays[restriction]
            shp["status"] = status  # type: ignore
            shp_list.append(shp)
        # Ensure the merged object is a GeoDataFrame, not a Series
        shp_restrictions_merged = gpd.GeoDataFrame(
            pd.concat(shp_list), geometry="geometry", crs=shp_list[0].crs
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
        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return shp_restrictions_merged

    def create_pv_centroids(
        self,
        scenario: Optional[str],
        energy: Literal["pv"] = "pv",
        restriction: Literal["free"] = "free",
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> Tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
        # error handling
        if energy != "pv":
            raise ValueError(f"Invalid value for energy: {energy}.\n\nExpected 'pv'")
        if restriction != "free":
            raise ValueError(
                f"Invalid value for restriction: {restriction}.\n\nExpected 'free'"
            )
        if scenario:
            save_fn_centroid = f"{self.main.outpaths['restriction']}shapes/{self.main.short}_{energy}_{restriction}_centroid_scenario_{scenario}.shp"
            save_fn_filtered = f"{self.main.outpaths['restriction']}shapes/{self.main.short}_{energy}_{restriction}_filtered_centroids_scenario_{scenario}.shp"
        else:
            save_fn_centroid = f"{self.main.outpaths['restriction']}shapes/{self.main.short}_{energy}_{restriction}_centroid.shp"
            save_fn_filtered = f"{self.main.outpaths['restriction']}shapes/{self.main.short}_{energy}_{restriction}_filtered_centroids.shp"
        check_existing_directory(save_fn_filtered)

        if not overwrite_check(save_fn_filtered, silent, overwrite, overwrite_all):
            centroids = gpd.read_file(save_fn_centroid)
            filtered = gpd.read_file(save_fn_filtered)
            if plotter:
                quick_plot("shape", centroids, f"{energy} {restriction} centroids")
                quick_plot("shape", filtered, f"{energy} {restriction} filtered")
            return centroids, filtered

        # actually creating file from here
        start_time = time.perf_counter()
        # load shapefile
        shp = self.overlay_shapes_restriction(
            energy=energy,
            scenario=scenario,
            restrictions=restriction,
            save=True,
            plotter=False,
            silent=True,
            overwrite=overwrite_all,
            overwrite_all=overwrite_all,
        )
        # explode shapefile to get unique polygons again
        shp_exploded = shp.explode(index_parts=False).reset_index(drop=True)  # type: ignore
        shp_exploded["area"] = shp_exploded.geometry.area

        # filter the polygons for area greater than 1ha (minimum size for one pv plant)
        shp_filtered = shp_exploded[shp_exploded["area"] > 10000].copy()  # type: ignore
        shp_filtered["centroid"] = (
            shp_filtered.geometry.representative_point()
        )  # representative_point(): Always finds a point that lies within the polygon’s actual boundaries, avoiding holes.
        shp_filtered["lon_centroid"] = shp_filtered["centroid"].x
        shp_filtered["lat_centroid"] = shp_filtered["centroid"].y

        centroids_gdf = shp_filtered[["centroid"]].set_geometry("centroid")

        if plotter:
            quick_plot("shape", centroids_gdf, f"{energy} {restriction} centroids")
            quick_plot("shape", shp_filtered, f"{energy} {restriction} filtered")
        if save:
            check_existing_directory(save_fn_centroid)
            check_existing_directory(save_fn_filtered)
            shp_filtered = shp_filtered.drop(columns=["centroid"])
            centroids_gdf.to_file(save_fn_centroid, driver="ESRI Shapefile", mode="w")
            shp_filtered.to_file(save_fn_filtered, driver="ESRI Shapefile", mode="w")
        print(
            f"Done! Created file {save_fn_filtered.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return centroids_gdf, shp_filtered
