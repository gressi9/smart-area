# landscape_services.py

import glob
import os
import geopandas as gpd
import pandas as pd

from typing import Dict, List, TYPE_CHECKING, Optional, Union

if TYPE_CHECKING:
    from main import Main

# import custom utility functions
from utils import (
    quick_plot,
    make_path,
    validate_inputs,
)

from config import scenarios

from pipeline import pipeline_step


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
        columns_to_fill = self.lq_df.columns[:6].tolist()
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
        scenario: Optional[str] = None,
        printer: bool = False,
    ) -> Dict[str, Dict[str, List[int]]]:
        validate_inputs(
            scenario,
            scenarios,
            "scenario",
        )
        if scenario:
            self.main.filepaths["lq_table"] = (
                f"X:/SmartArea/Tabellen/LQ_ingo_scenario_{scenario}.xlsx"
            )
            self.lq_df = (
                self.read_xlsx()
            )  # reload the DataFrame to use correct table source
        elif scenario is None:
            # Always reload the default file to avoid using a possibly modified scenario as source
            self.main.filepaths["lq_table"] = (
                f"X:/SmartArea/Tabellen/LQ_{self.main.short}.xlsx"
            )
            self.lq_df = self.read_xlsx()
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
                f"Names for LS from Table for region {self.main.region}: \n{ls_names_dict}\n"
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
                f"Names for AC from Table for region {self.main.region}: \n{ac_names_dict}\n"
            )

        return ac_names_dict

    def get_color_codes(
        self,
        printer: bool = False,
    ) -> Dict[str, Dict[str, Dict[int, str]]]:
        color_codes_list = self.lq_df["COLOR_CODE"].astype(str).tolist()

        color_dict = {
            lq: {
                ls: {
                    ac: cc
                    for ac in self.valid_ac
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
                for ls in self.valid_ls
                if ls
                in self.lq_df.loc[self.lq_df["LQ_TEXT"] == lq, "LS_TEXT"]
                .unique()  # type: ignore
                .tolist()
            }
            for lq in self.valid_lq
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
        lq_dict = {
            lq: {
                ls: {
                    ac: shp
                    for ac in self.valid_ac
                    if ac
                    in self.lq_df.loc[self.lq_df["LS_TEXT"] == ls, "AREA_CODE"]
                    .unique()  # type: ignore
                    .tolist()
                    for shp in self.shapes_list
                    if str(ac) in shp
                }
                for ls in self.valid_ls
                if ls
                in self.lq_df.loc[self.lq_df["LQ_TEXT"] == lq, "LS_TEXT"]
                .unique()  # type: ignore
                .tolist()
            }
            for lq in self.valid_lq
        }
        if printer:
            print(f"LQ Dictionary for region {self.main.region}:\n{lq_dict}\n")

        return lq_dict

    def _create_ls_output(
        self,
        ls_to_create: Optional[Union[str, List[str]]] = None,
        **kwargs,
    ) -> Dict[str, str]:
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
                save_fn = make_path(self.main.outpaths, "ls", f"{ls}", ".shp")
                results[ls] = save_fn
        return results

    @pipeline_step(
        output=lambda self, **kw: self._create_ls_output(**kw),
    )
    def create_ls(
        self,
        ls_to_create: Optional[Union[str, List[str]]] = None,
        save: bool = False,
        plotter: bool = False,
    ) -> Dict[str, str]:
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
                save_fn = make_path(self.main.outpaths, "ls", f"{ls}", ".shp")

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
                    shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")
                results[ls] = save_fn

        return results

    def _create_lq_output(
        self,
        lq_to_create: Optional[Union[str, List[str]]] = None,
        **kwargs,
    ) -> Dict[str, str]:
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
            save_fn = make_path(self.main.outpaths, "lq", f"{lq}", ".shp")
            results[lq] = save_fn
        return results

    @pipeline_step(
        output=lambda self, **kw: self._create_lq_output(**kw),
        deps=["create_ls"],
    )
    def create_lq(
        self,
        lq_to_create: Optional[Union[str, List[str]]] = None,
        save: bool = False,
        plotter: bool = False,
    ) -> Dict[str, str]:
        if lq_to_create:
            validate_inputs(
                lq_to_create,
                self.valid_lq,
                "lq_to_create",
            )
        results = {}
        # restructure lq_dict to have lq as top-level keys and shape paths as values
        for lq, ls_dict in self.lq_dict.items():
            if lq_to_create and lq not in lq_to_create:
                continue
            for ls in ls_dict.keys():
                self.lq_dict[lq][ls] = f"{self.main.outpaths['ls']}{ls}.shp"  # type: ignore
        for lq, ls_dict in self.lq_dict.items():
            # If `lq_to_create` is None, process all shapes
            # Otherwise, process only the shapes in `lq_to_create`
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
                if not fp or not os.path.exists(fp):  # type: ignore
                    print(f"🛠️ [create_lq]: skipping missing path: {fp}")
                    continue
                try:
                    g = gpd.read_file(fp).to_crs(self.main.crs)  # type: ignore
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
            save_fn = make_path(self.main.outpaths, "lq", f"{lq}", ".shp")
            if save:
                shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")
            results[lq] = save_fn

        return results

    @pipeline_step(
        output="{full_path}LQ.shp",
        deps=["create_lq"],
    )
    def create_full_lq(
        self,
        save: bool = False,
        plotter: bool = False,
    ) -> str:
        save_fn = make_path(
            self.main.outpaths,
            "full",
            "LQ",
            ".shp",
        )
        for lq in self.lq_dict.keys():
            self.lq_dict[lq] = f"{self.main.outpaths['lq']}{lq}.shp"  # type: ignore

        files = [fp for fp in self.lq_dict.values() if "EXC" not in fp]
        if not files:
            # nothing to concat
            raise ValueError("🛠️ [create_full_lq]: No files found to concatenate")
        sample = files[:5]
        print(f"🛠️ [create_full_lq]: 'FULL_LQ' -> {len(files)} files, sample: {sample}")
        frames = []
        for fp in files:
            try:
                g = gpd.read_file(fp).to_crs(self.main.crs)  # type: ignore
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
            shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")

        return save_fn
