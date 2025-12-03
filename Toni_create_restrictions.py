import geopandas as gpd  # type: ignore
import pandas as pd
import time
from typing import Dict, TYPE_CHECKING
from pathlib import Path

if TYPE_CHECKING:
    from Toni_code_complete import LQ


class CreateRestrictionMaps:

    def __init__(self, main: "LQ") -> None:
        self.main = main

    def read_shape_lq(self) -> gpd.GeoDataFrame:
        return gpd.read_file(f"{self.main.outpaths['full']}LQ.geojson")

    def select_restrictions_shape(
        self,
        energy: str,
        restrictions: list[str],
        save: bool = False,
        overwrite: bool = False,
        silent: bool = False,
    ) -> Dict[str, gpd.GeoDataFrame]:
        self.main.check_input(
            input_v=energy, input_list=self.main.energy, name="Energy", silent=True
        )
        self.main.check_input(
            input_v=restrictions,
            input_list=self.main.key_list_restrictions,
            name="Restriction",
            silent=True,
        )

        res_shp_dict = {}
        for r in restrictions:
            start_time = time.perf_counter()
            save_fn = f"{self.main.outpaths['shapes_restriction']}{self.main.short}_{energy}_{r}_base.geojson"
            print(f"Creating file for {save_fn.split('/')[-1]}...")
            restriction_ac_list = self.main.area_codes[energy][r]
            shp_lq = self.read_shape_lq()
            selected_shp = shp_lq[shp_lq["AREA_CODE"].isin(restriction_ac_list)]
            res_shp_dict[r] = selected_shp

            if save:
                self.main.check_existing_directory(save_fn)
                selected_shp[["geometry"]].to_file(save_fn, driver="GeoJSON", mode="w")

            print(
                f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds.\n"
            )

        return res_shp_dict

    def dissolve_shp(
        self,
        energy: str,
        restrictions: list[str],
        save: bool = False,
        plotter: bool = False,
        silent: bool = False,
        overwrite: bool = False,
    ) -> Dict[str, gpd.GeoDataFrame]:

        self.main.check_input(
            input_v=energy, input_list=self.main.energy, name="Energy", silent=True
        )
        self.main.check_input(
            input_v=restrictions,
            input_list=self.main.key_list_restrictions,
            name="Restriction",
            silent=True,
        )

        shp_dissolved_dict = {}
        check_list = []
        save_fn_dict = {}

        print("Check for existing dissolved files...")
        for r in restrictions:
            save_fn = f"{self.main.outpaths['shapes_restriction']}{self.main.short}_{energy}_{r}_dissolved.geojson"
            plot_title = f"Dissolved shape for {energy} {r} in {self.main.region}"
            save_fn_dict[r] = save_fn

            if not self.main.overwrite_check(save_fn, silent, overwrite):
                shp = gpd.read_file(save_fn)
                shp_dissolved_dict[r] = shp

                if plotter:
                    self.main.quick_plot("shape", shp, plot_title)
            else:
                check_list.append(r)
        print("Check complete.\n")

        # actually creating files from here
        if check_list != []:
            select_shp_dict = self.select_restrictions_shape(
                energy, check_list, save=save
            )
            for r, shp in select_shp_dict.items():
                start_time = time.perf_counter()
                print(f"Creating file for {save_fn_dict[r].split('/')[-1]}...")

                if shp.empty:
                    print(f"No data found for the given restriction: {r}.")
                    raise ValueError(f"No data found for the given restriction: {r}.")

                shp_dissolved = shp.dissolve()
                if plotter:
                    self.main.quick_plot(
                        "shape",
                        shp_dissolved,
                        f"Dissolved shape for {energy} {r} in {self.main.region}",
                    )

                if save:
                    self.main.check_existing_directory(save_fn_dict[r])
                    shp_dissolved[["geometry"]].to_file(
                        save_fn_dict[r], driver="GeoJSON", mode="w"
                    )

                shp_dissolved_dict[r] = shp_dissolved[["geometry"]]
                print(
                    f"Done! Created file {save_fn_dict[r].split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds.\n"
                )

        return shp_dissolved_dict

    def overlay_shapes_restriction(
        self,
        energy: str,
        restriction: list[str],
        save: bool = False,
        plotter: bool = False,
        silent: bool = False,
        overwrite: bool = False,
    ) -> Dict[str, gpd.GeoDataFrame]:
        self.main.check_input(
            input_v=energy, input_list=self.main.energy, name="Energy", silent=True
        )
        self.main.check_input(
            input_v=restriction,
            input_list=self.main.key_list_restrictions,
            name="Restriction",
            silent=True,
        )

        save_dict = {}
        plot_title_dict = {}
        output_dict = {}
        check_list = []

        print("Check for existing overlay files...")
        for r in restriction:
            save_fn = f"{self.main.outpaths['shapes_restriction']}{self.main.short}_{energy}_{r}_overlay.geojson"
            plot_title = f"Overlayed shape for {energy} {r} in {self.main.region}"

            check_exist = self.main.overwrite_check(save_fn, silent, overwrite)
            if check_exist == False:
                shp = gpd.read_file(save_fn)

                if plotter:
                    self.main.quick_plot("shape", shp, plot_title)
                output_dict[r] = shp
            else:
                check_list.append(r)
                save_dict[r] = save_fn
                plot_title_dict[r] = plot_title
        print("Check complete.\n")

        if check_list != []:
            # wenn free und res nicht drin, braucht man nicht alle shp!
            exc = gpd.read_file(f"{self.main.filepaths['exc']}").dissolve()[
                ["geometry"]
            ]

            if "free" in check_list:
                shp_dict = self.dissolve_shp(
                    energy,
                    ["exc", "free", "res"],
                    save=save,
                    plotter=plotter,
                    silent=silent,
                    overwrite=overwrite,
                )

            elif "res" in check_list:
                shp_dict = self.dissolve_shp(
                    energy,
                    ["exc", "res"],
                    save=save,
                    plotter=plotter,
                    silent=silent,
                    overwrite=overwrite,
                )
                shp_dict["free"] = None

            elif check_list == ["exc"]:
                shp_dict = self.dissolve_shp(
                    energy,
                    ["exc"],
                    save=save,
                    plotter=plotter,
                    silent=silent,
                    overwrite=overwrite,
                )
                shp_dict["res"] = None
                shp_dict["free"] = None

            layers_dict = {
                "exc": [shp_dict["exc"], exc],
                "res": [shp_dict["res"], shp_dict["exc"], exc],
                "free": [shp_dict["free"], shp_dict["exc"], shp_dict["res"], exc],
            }

            for r in check_list:
                # actually creating file from here
                print(f"Creating file for {save_dict[r].split('/')[-1]}...")
                start_time = time.perf_counter()

                # overlay shapefiles
                overlay = layers_dict[r][0]
                for layer in layers_dict[r][1:]:
                    overlay = overlay.overlay(layer, how="difference")

                if plotter:
                    self.main.quick_plot("shape", overlay, plot_title_dict[r])

                if save:
                    self.main.check_existing_directory(save_dict[r])
                    overlay.to_file(save_dict[r], driver="GeoJSON", mode="w")

                output_dict[r] = overlay
                print(
                    f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds.\n"
                )

        return output_dict

    def merge_full_restriction_map(
        self,
        energy: str,
        save: bool = False,
        plotter_merged: bool = True,
        plotter_all: bool = False,
        silent: bool = False,
        overwrite_all: bool = None,
        overwrite_merged: bool = None,
    ) -> gpd.GeoDataFrame:
        self.main.check_input(
            input_v=energy, input_list=self.main.energy, name="Energy", silent=True
        )

        save_fn = f"{self.main.outpaths['shapes_restriction']}{self.main.short}_{energy}_merged_full.geojson"
        self.main.check_existing_directory(save_fn)
        plot_title = f"Restriction map for {energy} in {self.main.region}"

        print("Check for existing merged file...")
        if not self.main.overwrite_check(save_fn, silent, overwrite_merged):
            shp = gpd.read_file(save_fn)
            if plotter_merged or plotter_all:
                self.main.quick_plot(
                    "shape", shp, plot_title, color_shape=True, exc=True
                )
            return shp
        print("Check complete.\n")

        # actually creating file from here
        start_time = time.perf_counter()
        shp_list = []  # List of shapefiles that will be merged
        overlay_shp_dict = self.overlay_shapes_restriction(
            energy,
            restriction=[*self.main.restrictions_dict.keys()],
            save=save,
            plotter=plotter_all,
            silent=silent,
            overwrite=overwrite_all,
        )

        for r in self.main.restrictions_dict.keys():
            shp = overlay_shp_dict[r]
            shp["status"] = self.main.restrictions_dict[
                r
            ]  # adds a column with restriction status to shapefile
            shp_list.append(shp)

        shp_restrictions_merged = gpd.pd.concat(shp_list)

        if plotter_merged:
            self.main.quick_plot(
                "shape", shp_restrictions_merged, plot_title, color_shape=True, exc=True
            )

        if save:
            shp_restrictions_merged.to_file(save_fn, driver="GeoJSON", mode="w")

        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds.\n"
        )

        return shp_restrictions_merged
