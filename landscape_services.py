# landscape_services.py

import glob
import time
import geopandas as gpd
import pandas as pd

from typing import Dict, List, TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from main import Main

# import custom utility functions
from utils import (
    check_existing_directory,
    overwrite_check,
    quick_plot,
)


class LandscapeServices:
    def __init__(self, main: "Main"):
        self.main = main

        # Load the data once in the constructor
        self.lq_df = self.read_xlsx()
        self.fill_columns()  # fills empty rows with the previous row's values

        self.valid_ls_survey = [
            x for x in self.valid_ls if x not in ["MIL", "TEX"]
        ]  # list where 'MIL' and 'TEX' are removed for the survey data

        # Initialize dicts once
        self.cc_dict = self.get_color_codes()
        self.lq_names_dict = self.create_lq_names_dict()
        self.ls_names_dict = self.create_ls_names_dict()
        self.ac_names_dict = self.create_ac_names_dict()

        # Initialize shape files list once
        self.shapes_list: List[str] = glob.glob(
            self.main.filepaths["shapes"]
        )  # change directory if necessary

        # Create the LQ dictionary once
        self.lq_dict = self.create_lq_dict()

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

    def read_xlsx(self) -> pd.DataFrame:
        df = pd.read_excel(self.main.filepaths["lq_table"], header=0, usecols="A:P")
        return df

    def fill_columns(
        self,
        mindex: bool = False,
        printer: bool = False,
    ) -> None:
        columns_to_fill = [
            "Landschaftsqualitäten",
            "LQ",
            "LQ_TEXT",
            "Landschaftsleistung",
            "LS",
            "LS_TEXT",
        ]
        self.lq_df[columns_to_fill] = self.lq_df[
            columns_to_fill
        ].ffill()  # forward fill the columns, assign the filled columns back to original df

        if printer:
            print(f"Filled Dataframe for region {self.main.region}:\n{self.lq_df}\n")

        # optional setting of a multiindex for the dataframe (is not necessary as of now for the next steps, can be used for a better overview of the table)
        if mindex:
            self.lq_df = self.lq_df.set_index(columns_to_fill)

    def get_area_codes_restriction(
        self,
        scenario: Optional[str],
        printer: bool = False,
    ) -> Dict[str, Dict[str, List[int]]]:
        if scenario == "nature":
            self.main.filepaths["lq_table"] = (
                f"X:/SmartArea/Tabellen/LQ_ingo_scenario_{scenario}.xlsx"
            )
            self.lq_df = (
                self.read_xlsx()
            )  # reload the DataFrame to use correct table source
        elif scenario is None:
            # Always reload the default file
            self.main.filepaths["lq_table"] = (
                f"X:/SmartArea/Tabellen/LQ_{self.main.short}.xlsx"
            )
            self.lq_df = self.read_xlsx()
        area_code_columns = [
            x for x in self.lq_df.columns if x.startswith(tuple(self.main.energy))
        ]

        area_codes = {
            e: {
                col.split("_")[-1]: self.lq_df[self.lq_df[col].notnull()]["AREA_CODE"]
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

    def create_lq_names_dict(
        self,
        printer: bool = False,
    ) -> Dict[str, str]:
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

    def create_ls_names_dict(
        self,
        printer: bool = False,
    ) -> Dict[str, str]:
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
                f"Names for LQ from Table for region {self.main.region}: \n{ls_names_dict}\n"
            )

        return ls_names_dict

    def create_ac_names_dict(
        self,
        printer: bool = False,
    ) -> Dict[str, str]:
        ac_names_dict = {}
        for ac in self.valid_ac:
            name = self.lq_df.loc[self.lq_df["AREA_CODE"] == ac, "AREA_TEXT"].iloc[0]  # type: ignore
            ac_names_dict[ac] = name

        if printer:
            print(
                f"Names for LQ from Table for region {self.main.region}: \n{ac_names_dict}\n"
            )

        return ac_names_dict

    def get_color_codes(
        self,
        printer: bool = False,
    ) -> Dict[str, Dict[str, Dict[int, str]]]:
        lq_list = self.lq_df["LQ_TEXT"].unique().tolist()
        ls_list = self.lq_df["LS_TEXT"].unique().tolist()
        area_codes = self.lq_df["AREA_CODE"].unique().tolist()
        color_codes_list = self.lq_df["COLOR_CODE"].astype(str).tolist()

        color_dict = {
            lq: {
                ls: {
                    ac: cc
                    for ac in area_codes
                    if ac
                    in self.lq_df.loc[self.lq_df["LS_TEXT"] == ls, "AREA_CODE"]
                    .unique()  # type: ignore
                    .tolist()
                    for cc in color_codes_list
                    if cc
                    in self.lq_df.loc[
                        self.lq_df["AREA_CODE"] == ac, "COLOR_CODE"
                    ].tolist()  # type: ignore
                }
                for ls in ls_list
                if ls
                in self.lq_df.loc[self.lq_df["LQ_TEXT"] == lq, "LS_TEXT"]
                .unique()  # type: ignore
                .tolist()
            }
            for lq in lq_list
        }

        if printer:
            print(
                f"Extracted color codes from Table for region {self.main.region}: \n{color_dict}\n"
            )

        return color_dict

    def create_lq_dict(
        self,
        printer: bool = False,
    ) -> Dict[str, Dict[str, Dict[int, str]]]:
        lq_list = self.lq_df["LQ_TEXT"].unique().tolist()
        ls_list = self.lq_df["LS_TEXT"].unique().tolist()
        area_codes = self.lq_df["AREA_CODE"].unique().tolist()

        lq_dict = {
            lq: {
                ls: {
                    ac: shp
                    for ac in area_codes
                    if ac
                    in self.lq_df.loc[self.lq_df["LS_TEXT"] == ls, "AREA_CODE"]
                    .unique()  # type: ignore
                    .tolist()
                    for shp in self.shapes_list
                    if str(ac) in shp
                }
                for ls in ls_list
                if ls
                in self.lq_df.loc[self.lq_df["LQ_TEXT"] == lq, "LS_TEXT"]
                .unique()  # type: ignore
                .tolist()
            }
            for lq in lq_list
        }
        if printer:
            print(f"LQ Dictionary for region {self.main.region}:\n{lq_dict}\n")
        return lq_dict

    def create_ls(
        self,
        shapes_to_create: Optional[List[str]] = None,
        save: bool = True,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        if shapes_to_create and not set(shapes_to_create).issubset(self.valid_ls):
            invalid_shapes = [
                shape for shape in shapes_to_create if shape not in self.valid_ls
            ]
            raise ValueError(
                f"Invalid shape(s): {', '.join(invalid_shapes)}. Valid shapes are: {', '.join(self.valid_ls)}."
            )

        for ls_dict in self.lq_dict.values():
            # If `shapes_to_create` is None, process all shapes
            # Otherwise, process only the shapes in `shapes_to_create`
            for ls, shape_dict in ls_dict.items():
                if shapes_to_create and ls not in shapes_to_create:
                    continue
                save_fn = f"{self.main.outpaths['ls']}{ls}.shp"
                title = f"{ls} in {self.main.region}"
                if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                    shp = gpd.read_file(save_fn)
                    if plotter:
                        quick_plot("shape", shp, title)
                    continue

                print(f"Creating file {save_fn.split('/')[-1]}...")
                start_time = time.perf_counter()
                shp = gpd.pd.concat(
                    [
                        gpd.read_file(filepath).to_crs(self.main.crs)
                        for filepath in shape_dict.values()
                    ]
                )
                shp = gpd.GeoDataFrame(
                    shp, geometry="geometry", crs=self.main.crs
                )  # Ensure GeoDataFrame
                shp = shp.drop(columns=["Shape_Area", "Shape_Leng"])
                if plotter:
                    quick_plot("shape", shp, title)
                if save:
                    check_existing_directory(self.main.outpaths["ls"])
                    shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")
                print(
                    f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
                )

    def create_lq(
        self,
        shapes_to_create: Optional[List[str]] = None,
        save: bool = True,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        if shapes_to_create and not set(shapes_to_create).issubset(self.valid_lq):
            invalid_shapes = [
                shape for shape in shapes_to_create if shape not in self.valid_lq
            ]
            raise ValueError(
                f"Invalid shape(s): {', '.join(invalid_shapes)}. Valid shapes are: {', '.join(self.valid_lq)}."
            )

        for lq, ls_dict in self.lq_dict.items():
            # If `shapes_to_create` is None, process all shapes
            # Otherwise, process only the shapes in `shapes_to_create`
            if shapes_to_create and lq not in shapes_to_create:
                continue
            save_fn = f"{self.main.outpaths['lq']}{lq}.shp"
            title = f"{lq} in {self.main.region}"
            if not overwrite_check(
                save_fn,
                silent,
                overwrite,
                overwrite_all,
            ):
                shp = gpd.read_file(save_fn)
                if plotter:
                    quick_plot("shape", shp, title)
                continue

            print(f"Creating file {save_fn.split('/')[-1]}...")
            start_time = time.perf_counter()
            shp = gpd.pd.concat(
                [
                    gpd.read_file(filepath).to_crs(self.main.crs)
                    for shape_dict in ls_dict.values()
                    for filepath in shape_dict.values()
                ]
            )
            shp = gpd.GeoDataFrame(
                shp, geometry="geometry", crs=self.main.crs
            )  # Ensure GeoDataFrame
            shp = shp.drop(columns=["Shape_Area", "Shape_Leng"])
            if plotter:
                quick_plot("shape", shp, title)
            if save:
                check_existing_directory(self.main.outpaths["lq"])
                shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")
            print(
                f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
            )

    def create_full_lq(
        self,
        save: bool = True,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> gpd.GeoDataFrame:
        save_fn = f"{self.main.outpaths['full']}LQ.shp"
        title = f"LQ for {self.main.region}"
        if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
            shp = gpd.read_file(save_fn)
            if plotter:
                quick_plot("shape", shp, title)
            return shp

        print(f"Creating file {save_fn.split('/')[-1]}...")
        start_time = time.perf_counter()
        shp = gpd.pd.concat(
            [
                gpd.read_file(filepath).to_crs(self.main.crs)
                for ls_dict in self.lq_dict.values()
                for shape_dict in ls_dict.values()
                for filepath in shape_dict.values()
                if "EXC" not in filepath
            ]
        )
        shp = gpd.GeoDataFrame(
            shp, geometry="geometry", crs=self.main.crs
        )  # Ensure GeoDataFrame
        shp = shp.drop(columns=["Shape_Area", "Shape_Leng"])
        if plotter:
            quick_plot("shape", shp, title)
        if save:
            check_existing_directory(self.main.outpaths["full"])
            shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")
        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )
        return shp

    def create_all(
        self,
        save: bool = True,
        plotter: bool = False,
        silent: bool = True,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        start_time = time.perf_counter()
        self.create_ls(
            shapes_to_create=None,
            save=save,
            plotter=plotter,
            silent=silent,
            overwrite=overwrite,
            overwrite_all=overwrite_all,
        )
        self.create_lq(
            shapes_to_create=None,
            save=save,
            plotter=plotter,
            silent=silent,
            overwrite=overwrite,
            overwrite_all=overwrite_all,
        )
        self.create_full_lq(
            save=save,
            plotter=plotter,
            silent=silent,
            overwrite=overwrite,
            overwrite_all=overwrite_all,
        )
        end_time = time.perf_counter()
        print(f"{self.main.short} completed in: {end_time - start_time:0.2f}s")
