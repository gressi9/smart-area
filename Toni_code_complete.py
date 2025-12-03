# To do: geojson for all generated shapes and for constant shapes (aoi for example)

# -*- coding: utf-8 -*-
"""
Created on Mon Aug 26 15:38:30 2024

@author: gresshlu
"""

import geopandas as gpd  # type: ignore
import pandas as pd
import time
import glob
from collections import OrderedDict, Counter, defaultdict
from typing import Any, Dict, List, Literal, Optional, Set, Tuple, Union
import numpy as np
import rasterio as rio
from rasterio import features
from rasterio import transform
from rasterio.plot import plotting_extent
import re
import string
from sklearn.decomposition import PCA
import matplotlib.pyplot as plt
import matplotlib as mpl
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
from matplotlib_scalebar.scalebar import ScaleBar
from matplotlib import rcParams
import matplotlib.image as img
import matplotlib.patheffects as path_effects
import matplotlib.lines as mlines  # , Line2D
from matplotlib.colors import ListedColormap
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Patch
import seaborn as sns
import scipy.cluster.hierarchy as shc
import textwrap
import math
from pathlib import Path

# custom data imports
from config import (
    filepaths_ingo,
    outpaths_ingo,
    filepaths_lauspree,
    outpaths_lauspree,
    energy,
)

from Toni_translate import translations

from plotting_constants import (
    dpi,
    color_wind,
    color_pv,
    cmap_raster,
    cmap_shape,
    category_colors,
    fp_north_arrow,
    fp_shape_ger,
    fontsizes_cluster,
    fontsizes_lq_plots,
    fontsizes_lq_plots,
)

# custom function imports
from translations import translate
from utils import (
    convert_string_to_list,
    check_existing_directory,
    overwrite_check,
    check_substring_list,
    create_raster,
    format_p,
)

from Toni_create_lq import CreateLQ
from Toni_create_restrictions import CreateRestrictionMaps
from Toni_create_raster_from_shapes import CreateRasterFromShapes
from Toni_create_plot import Plotting

from Toni_helper import Helper

sns.set_style("whitegrid", {"axes.grid": True})


class LQ(Helper):

    # Class variables
    translations = translations

    # Plotting
    fp_north_arrow = fp_north_arrow
    fp_shape_ger = fp_shape_ger
    cmap = cmap_raster
    fontsizes_lq_plots = fontsizes_lq_plots
    dpi = dpi
    color_wind = color_wind
    color_pv = color_pv

    def __init__(
        self,
        filepaths: Dict[str, str],
        region: str,
        short: str,
        crs: str,
        outpaths: Dict[str, str],
        outpaths_maps: Dict[str, str],
        energy_dict: Dict[str, str],
        exclusion_dict: Dict[str, str],
        crs_name: str,
    ):
        super().__init__(filepaths)
        self.region = region
        self.short = short
        self.crs = crs
        self.outpaths = outpaths
        self.outpaths_maps = outpaths_maps
        self.energy = [*energy_dict.keys()]
        self.energy_dict = energy_dict
        self.exclusion_dict = exclusion_dict
        self.valid_exc_lq, self.valid_exc_ls = self.get_valid_exc()

        # Other classes
        self.create_lq_instance = CreateLQ(self)
        self.create_restrictions_instance = CreateRestrictionMaps(self)
        self.create_raster_instance = CreateRasterFromShapes(self)
        self.plotting_instance = Plotting(self)

        # Initialize shape files list once
        self.shapes_list: List[str] = (
            self.get_shp_list()
        )  # change directory if necessary

        # Load the Excel data once in the constructor and fill the columns
        self.lq_df = self.read_xlsx()
        self.fill_columns()

        # Initialize lists for valid inputs once
        self.valid_ls = [*self.lq_df["LS_TEXT"].unique()]
        self.valid_lq = [*self.lq_df["LQ_TEXT"].unique()]
        self.valid_ac = self.get_valid_ac()

        # Create the LQ dictionary once
        self.lq_dict = self.create_lq_dict()

        # Initialize dicts once
        self.cc_dict = self.get_color_codes()
        self.lq_names_dict = self.create_lq_names_dict()
        self.ls_names_dict = self.create_ls_names_dict()
        self.ac_names_dict = self.create_ac_names_dict()

        # Initialize variables for restriction-shapefiles
        self.area_codes = self.get_area_codes_restriction()
        self.key_list_restrictions = [*self.area_codes[self.energy[0]].keys()]
        self.restrictions_dict = {
            "exc": "excluded",
            "res": "restricted",
            "free": "potentially free",
        }

        ### Raster ###
        self.res = 10
        self.r_meta = self.raster_meta()
        self.temp_save = 0  # for saving temporary files with unique index

        ### Maps ###
        self.crs_name = crs_name
        self.minval = None
        self.maxval = None
        self.language = "de"
        self.position_north_arrow = "upper right"
        self.position_inset_map = "upper left"

    ##########################################################################################################################################################################
    ################### TABLE ################################################################################################################################################
    ##########################################################################################################################################################################

    def get_shp_list(self) -> List[str]:
        # Extracts list of input shapes and converts them to GeoJSON format.
        shapes_list = []
        shapes_list_shp = glob.glob(f"{self.filepaths['shapes']}*.shp")
        shapes_list_geojson = glob.glob(f"{self.filepaths['shapes']}*.geojson")
        if shapes_list_shp:
            print(
                f"Found {len(shapes_list_shp)} shape files in {self.filepaths['shapes']} that need to be converted to GeoJSON format."
            )
            for shape in shapes_list_shp:
                path = self.shp_to_geojson(shape)
                shapes_list.append(path)
            return shapes_list
        else:
            return shapes_list_geojson

    def shp_to_geojson(self, shape_path: str, output_path: str = None) -> str:
        # Converts a shapefile to GeoJSON format if it is a .shp file.
        if not shape_path.endswith(".shp") and not shape_path.endswith(".geojson"):
            raise ValueError(
                f"Provided shape path {shape_path} is not a valid shapefile or GeoJSON."
            )

        if shape_path.endswith(".geojson"):
            return shape_path
        else:
            print(f"Converting {shape_path} to GeoJSON...")
            shp_name = Path(shape_path).stem
            if not output_path:
                new_path = f"{self.filepaths['shapes']}{shp_name}.geojson"
            else:
                new_path = f"{output_path}{shp_name}.geojson"
            shp_file = gpd.read_file(shape_path)
            shp_file.to_file(new_path, driver="GeoJSON")
            return new_path

    def read_xlsx(self) -> Optional[pd.DataFrame]:
        # Reads the Excel file containing the LQ data and returns it as a DataFrame.
        try:
            df = pd.read_excel(self.filepaths["lq_table"], header=0)
            # df = pd.read_excel(self.filepaths['lq_table'], header=0, usecols='A:P')
            return df
        except Exception as e:
            print(f"Error loading data: {e}")
            return None

    def get_valid_exc(self):
        valid_exc_lq = [*self.exclusion_dict.keys()]
        valid_exc_ls = []

        for lq in self.exclusion_dict:
            for ls in self.exclusion_dict[lq]:
                valid_exc_ls.append(ls)

        return valid_exc_lq, valid_exc_ls

    def get_valid_ac(self):
        valid_ac = []
        df_ac = [int(i) for i in [*self.lq_df["AREA_CODE"].unique()] if i < 9000]
        for ac in df_ac:
            for shp in self.shapes_list:
                if str(ac) in shp:
                    valid_ac.append(ac)
        return valid_ac

    def fill_columns(self, mindex: bool = False, printer: bool = False) -> None:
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
            print(f"Filled Dataframe for region {self.region}:\n{self.lq_df}\n")

        # optional setting of a multiindex for the dataframe (is not necessary as of now for the next steps, can be used for a better overview of the table)
        if mindex:
            self.lq_df = self.lq_df.set_index(columns_to_fill)

    def get_area_codes_restriction(
        self, printer: bool = False
    ) -> Dict[str, Dict[str, List[int]]]:
        area_code_columns = [
            x for x in self.lq_df.columns if x.startswith(tuple(self.energy))
        ]
        area_codes = {
            e: {
                col.split("_")[-1]: [
                    int(i)
                    for i in [
                        *self.lq_df[self.lq_df[col].notnull()]["AREA_CODE"].unique()
                    ]
                    if i in self.valid_ac
                ]
                for col in area_code_columns
                if e in col
            }
            for e in self.energy
        }

        if printer:
            print(f"Area codes for region {self.region}:\n\n{area_codes}\n")

        return area_codes

    def create_lq_names_dict(self, printer: bool = False) -> Dict[str, str]:
        lq_names_dict = {}
        for lq in self.valid_lq:
            name = self.lq_df.loc[
                self.lq_df["LQ_TEXT"] == lq, "Landschaftsqualitäten"
            ].iloc[0]
            lq_names_dict[lq] = name

        if printer:
            print(
                f"Names for LQ from Table for region {self.region}: \n{lq_names_dict}\n"
            )

        return lq_names_dict

    def create_ls_names_dict(self, printer: bool = False) -> Dict[str, str]:
        ls_names_dict = {}
        for ls in self.valid_ls:
            name = self.lq_df.loc[
                self.lq_df["LS_TEXT"] == ls, "Landschaftsleistung"
            ].iloc[0]
            ls_names_dict[ls] = name

        if printer:
            print(
                f"Names for LQ from Table for region {self.region}: \n{ls_names_dict}\n"
            )

        return ls_names_dict

    def create_ac_names_dict(self, printer: bool = False) -> Dict[str, str]:
        ac_names_dict = {}
        for ac in self.valid_ac:
            name = self.lq_df.loc[self.lq_df["AREA_CODE"] == ac, "AREA_TEXT"].iloc[0]
            ac_names_dict[ac] = name

        if printer:
            print(
                f"Names for LQ from Table for region {self.region}: \n{ac_names_dict}\n"
            )

        return ac_names_dict

    def get_color_codes(
        self, printer: bool = False
    ) -> Dict[str, Dict[str, Dict[int, str]]]:
        area_codes = self.valid_ac

        color_dict = {}
        for ac in area_codes:
            color = self.lq_df.loc[self.lq_df["AREA_CODE"] == ac, "COLOR_CODE"].iloc[0]
            color_dict[ac] = color

        if printer == True:
            print(
                f"Extracted color codes from Table for region {self.region}: \n{color_dict}\n"
            )

        return color_dict

    def create_lq_dict(
        self, printer: bool = False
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
                    .unique()
                    .tolist()
                    for shp in self.shapes_list
                    if str(ac) in shp
                }
                for ls in ls_list
                if ls
                in self.lq_df.loc[self.lq_df["LQ_TEXT"] == lq, "LS_TEXT"]
                .unique()
                .tolist()
            }
            for lq in lq_list
        }
        if printer:
            print(f"LQ Dictionary for region {self.region}:\n{lq_dict}\n")
        return lq_dict

    def raster_meta(self):
        aoi = gpd.read_file(self.filepaths["aoi"])
        self.xmin, self.ymin, self.xmax, self.ymax = aoi.total_bounds
        w = (self.xmax - self.xmin) // self.res
        h = (self.ymax - self.ymin) // self.res

        out_meta = {
            "driver": "GTiff",
            "dtype": "float32",
            "height": h,
            "width": w,
            "nodata": 0,
            "count": 1,
            "crs": self.crs,
            "transform": transform.from_bounds(
                self.xmin, self.ymin, self.xmax, self.ymax, w, h
            ),
            "compress": "lzw",
        }

        return out_meta

    ##########################################################################################################################################################################
    ################### DLM-IMPLEMENTATION ###################################################################################################################################
    ##########################################################################################################################################################################

    ##########################################################################################################################################################################
    ################### CREATE SHAPES ########################################################################################################################################
    ##########################################################################################################################################################################

    def selection(
        self,
        direction: str = None,
        LQ: list[str] = None,
        LS: list[str] = None,
        AC: list[int] = None,
        all: bool = False,
    ) -> List[str]:
        # Function for selecting LQ, LS and/or AC either upwards or downwards (can also be None and selects only the unput one gives)
        # Returns three lists: lq_selection, ls_selection and ac_selection (even if a list is empty)
        # if all is true, all shapefiles will be selected

        ls_selection, lq_selection, ac_selection = [], [], []

        LQ_acceptable = [i for i in self.valid_lq if i not in self.valid_exc_lq] + [
            "LQ"
        ]
        LS_acceptable = [i for i in self.valid_ls if i not in self.valid_exc_ls]
        AC_acceptable = [str(i) for i in self.valid_ac if i < 9000]

        # Turns input AC to string if not str already.
        if AC != None:
            AC = [str(i) for i in AC]

        # Check if input of variables is valid
        self.check_input(
            input_v=str(all),
            input_list=["False", "True"],
            name="all Files?",
            silent=True,
        )
        if not all:
            self.check_input(
                input_v=LQ,
                input_list=LQ_acceptable,
                name="LQ",
                silent=True,
                none_ok=True,
            )
            self.check_input(
                input_v=LS,
                input_list=LS_acceptable,
                name="LS",
                silent=True,
                none_ok=True,
            )
            self.check_input(
                input_v=AC,
                input_list=AC_acceptable,
                name="AC",
                silent=True,
                none_ok=True,
            )
            direction = self.check_input(
                input_v=direction,
                input_list=["up", "down", "none"],
                name="Direction",
                include_all=False,
                convert_to_str=True,
                question="Which direction do you want to use? You can choose between 'up', 'down' and 'none'.\nUp means, that all categories above your selection will also be selected. Down means, that all categories below your selection will also be selected.\nIf direction = none, no additional shapes will be selected in either direction.",
            )

        # If no input is given, user will be asked
        if not any([LQ, LS, AC]) and not all:
            print("All input variables are None. Asking user for input...")
            LQ, LS, AC = [], [], []

            while True:
                category = self.check_input(
                    question="Please select one of the categories",
                    input_list=["LQ", "LS", "AC", "all files"],
                    name="Category",
                    include_all=False,
                )
                if category == ["all"]:
                    all = True
                    print(f"You selected all shapefiles.\n")
                    break
                if category == ["LQ"]:
                    LQ = self.check_input(
                        name="LQ",
                        input_list=LQ_acceptable,
                        ask_again=True,
                    )
                    print(f"Selected LQ: {LQ}")

                if category == ["LS"]:
                    LS = self.check_input(
                        input_list=LS_acceptable,
                        name="LS",
                        ask_again=True,
                    )
                    print(f"Selected LS: {LS}")

                if category == ["AC"]:
                    AC = self.check_input(
                        input_list=AC_acceptable,
                        name="AC",
                        ask_again=True,
                    )
                    print(f"Selected AC: {AC}")

                more = self.check_input(
                    input_list=["y", "n"],
                    name="Selection",
                    input_v=None,
                    include_all=False,
                    question="Do you want to select more categories for LQ, LS or AC?",
                    silent=True,
                )
                print(more)
                if more == ["n"]:
                    break

            LQ, LS, AC = (
                list(OrderedDict.fromkeys(LQ)),
                list(OrderedDict.fromkeys(LS)),
                list(OrderedDict.fromkeys(AC)),
            )

        # If AC is all and direction is up, all Layers were selected -> all = True
        if AC != None and "all" in AC and direction == "up":
            all = True

        # Selection is made
        if all != True:
            if LQ:
                if direction == "down" and "LQ" in LQ:
                    lq_selection, ls_selection, ac_selection = (
                        LQ_acceptable,
                        LS_acceptable,
                        AC_acceptable,
                    )
                else:
                    for i in LQ:
                        lq_selection.append(i)
                        if direction == "down":
                            for s in self.lq_dict[i]:
                                ls_selection.append(s)
                                for a in self.lq_dict[i][s]:
                                    ac_selection.append(a)

            if LS != None:

                if "all" in LS:
                    ls_selection = LS_acceptable
                    if direction == "down":
                        ac_selection = AC_acceptable
                    if direction == "up":
                        lq_selection = LQ_acceptable
                else:
                    for i in LS:
                        print(i)
                        ls_selection.append(i)
                        for q in self.lq_dict:
                            if i in self.lq_dict[q]:
                                if direction == "down":
                                    ac_selection.extend(self.lq_dict[q][i].keys())
                                if direction == "up" and q not in lq_selection:
                                    lq_selection.append(q)

            if AC != None:
                if "all" in AC:
                    ac_selection = AC_acceptable
                else:
                    for i in AC:
                        ac_selection.append(i)
                        if direction == "up":
                            for q in self.lq_dict:
                                for s in self.lq_dict[q]:
                                    if i in self.lq_dict[q][s]:
                                        if s not in ls_selection:
                                            ls_selection.append(s)
                                        if q not in lq_selection:
                                            lq_selection.append(q)

            if direction == "up" and "LQ" not in lq_selection:
                lq_selection.append("LQ")

        # If all = True, all Layers will be selected
        else:
            lq_selection, ls_selection, ac_selection = (
                LQ_acceptable,
                LS_acceptable,
                AC_acceptable,
            )

        return lq_selection, ls_selection, ac_selection

    ##########################################################################################################################################################################
    ################### MAPS #################################################################################################################################################
    ##########################################################################################################################################################################


# Reihenfolge von lauspree auf ingo anwenden
# Alle Karten nochmal neu speichern
# Kartenabschnitt eventuell etwas übersichtlicher machen (blick selber nicht durch)
# GUI testen mit Kartenbereich
