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

from typing import Any, Literal, TYPE_CHECKING, Tuple

if TYPE_CHECKING:
    from Toni_code_complete import LQ

from utils import (
    print_save_message,
    check_existing_directory,
    create_raster,
    overwrite_check,
    format_p,
)


class CreateLQ:
    def __init__(self, main: "LQ"):
        self.main = main

    def create_ls(
        self,
        shapes_to_create: List[str] = None,
        to_return: bool = False,
        create_above: bool = None,
        save: bool = True,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
    ) -> Dict[str, gpd.GeoDataFrame]:
        shapes_to_create = self.main.check_input(
            input_v=shapes_to_create,
            input_list=[e for e in self.main.valid_ls if e not in ["MIL", "TEX"]],
            name="LS to create",
        )

        if to_return:
            output_shp = {}

        lq_selection, ls_selection, ac_selection = self.main.selection(
            direction="up", LS=shapes_to_create
        )
        lq_selection.remove("LQ")

        for lq in lq_selection:
            for ls in shapes_to_create:
                if ls in [*self.main.lq_dict[lq].keys()]:
                    save_fn = f"{self.main.outpaths['ls']}{ls}.geojson"
                    title = f"{ls} in {self.main.region}"
                    if not self.main.overwrite_check(save_fn, silent, overwrite):
                        shp = gpd.read_file(save_fn)
                        if to_return:
                            output_shp[ls] = shp
                        if plotter:
                            self.main.quick_plot("shape", shp, title)
                            continue
                    print(f"Creating file{save_fn.split('/')[-1]}...")
                    start_time = time.perf_counter()
                    shp = gpd.pd.concat(
                        [
                            gpd.read_file(filepath).to_crs(self.crs)
                            for filepath in self.main.lq_dict[lq][ls].values()
                        ]
                    )
                    if to_return:
                        output_shp[ls] = shp
                    if plotter:
                        self.main.quick_plot(
                            "shape",
                            shp,
                            title,
                        )
                    if save:
                        self.main.check_existing_directory(self.main.outpaths["ls"])
                        shp.to_file(save_fn, driver="GeoJSON", mode="w")
                    print(
                        f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
                    )

        if create_above:
            self.create_lq(
                shapes_to_create=lq_selection,
                save=save,
                plotter=plotter,
                silent=silent,
                overwrite_lq=True,
            )
            self.create_full_lq(overwrite=True)

        if to_return:
            return output_shp

    def create_lq(
        self,
        shapes_to_create: List[str] = None,
        to_return: bool = False,
        save: bool = True,
        plotter: bool = True,
        silent: bool = False,
        overwrite_lq: bool = False,
        overwrite_ls: bool = False,
    ) -> Dict[str, gpd.GeoDataFrame]:
        shapes_to_create = self.main.check_input(
            input_v=shapes_to_create,
            input_list=[
                e
                for e in self.main.valid_lq
                if e not in [*self.main.exclusion_dict.keys()]
            ],
            name="LQ to create",
        )

        if to_return:
            output_shp = {}

        for lq in shapes_to_create:
            save_fn_lq = f"{self.main.outpaths['lq']}{lq}.geojson"
            title = f"{lq} in {self.main.region}"
            if not self.main.overwrite_check(save_fn_lq, silent, overwrite_lq):
                shp = gpd.read_file(save_fn_lq)
                if to_return:
                    output_shp[lq] = shp
                if plotter:
                    self.main.quick_plot("shape", shp, title)
            else:
                print(f"Creating file {save_fn_lq.split('/')[-1]}...")
                start_time = time.perf_counter()
                ls_selection = [*self.main.lq_dict[lq].keys()]
                print(ls_selection)

                ls = self.create_ls(
                    shapes_to_create=ls_selection,
                    to_return=True,
                    save=save,
                    plotter=plotter,
                    silent=silent,
                    overwrite=overwrite_ls,
                )
                print("LS created or loaded")
                ls_shps = [shp for shp in ls.values()]
                merged_shp = gpd.pd.concat(ls_shps)
                ls = None
                if to_return:
                    output_shp[lq] = merged_shp

                if plotter:
                    self.main.quick_plot("shape", merged_shp, title)

                if save:
                    self.main.check_existing_directory(self.main.outpaths["lq"])
                    merged_shp.to_file(save_fn_lq, driver="GeoJSON", mode="w")

                print(
                    f"Done! Created file {save_fn_lq.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds.\n"
                )
            if to_return:
                return output_shp

    def create_full_lq(
        self,
        to_return: bool = False,
        save: bool = True,
        plotter: bool = True,
        silent: bool = False,
        overwrite_full_lq: bool = False,
        overwrite_lq: bool = False,
        overwrite_ls: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        if overwrite_all == True:
            overwrite_full_lq = overwrite_lq = overwrite_ls = True

        save_fn = f"{self.main.outpaths['full']}LQ.geojson"
        title = f"LQ for {self.main.region}"
        if not self.main.overwrite_check(save_fn, silent, overwrite_full_lq):
            shp = gpd.read_file(save_fn)
            if plotter:
                self.main.quick_plot("shape", shp, title)
            if to_return:
                return shp
        else:
            lq = self.create_lq(
                shapes_to_create=["all"],
                to_return=True,
                save=save,
                plotter=plotter,
                silent=silent,
                overwrite_lq=overwrite_lq,
                overwrite_ls=overwrite_ls,
            )

            print(f"Creating file {save_fn.split('/')[-1]}...")
            start_time = time.perf_counter()
            shp = gpd.pd.concat([*lq.values()])
            if plotter:
                self.main.quick_plot(type="shape", file=shp, title=title)
            if save:
                self.main.check_existing_directory(self.main.outpaths["full"])
                shp.to_file(save_fn, driver="GeoJSON", mode="w")
            print(
                f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
            )
            if to_return:
                return shp
