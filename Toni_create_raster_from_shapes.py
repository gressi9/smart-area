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
from typing import Dict, TYPE_CHECKING


if TYPE_CHECKING:
    from Toni_code_complete import LQ


class CreateRasterFromShapes:

    def __init__(self, main: "LQ") -> None:
        self.main = main

    def read_raster(self, path):
        with rio.open(path) as src:
            self.main.bounds = plotting_extent(src)
            self.main.minval = np.nanmin(src.read(1)).astype(float)
            self.main.maxval = np.nanmax(src.read(1)).astype(float)

    def set_raster_resolution(self, res: int) -> None:
        self.res = res

    def aoi_mask(self, overwrite: bool = False):
        aoi = gpd.read_file(self.main.filepaths["aoi"])
        aoi_mask = self.shape_to_raster(
            aoi,
            f"{self.main.outpaths['raster']}{self.main.short}_aoi_mask.tif",
            specific_value=1,
            overwrite_raster=overwrite,
        )
        return aoi_mask

    def shape_to_raster(
        self,
        gdf: gpd.GeoDataFrame,  # The GeoDataFrame containing the shapes to be rasterized
        raster_fn: str,  # The filename of the raster to be created
        value_column: str = None,  # The column name to be used for raster values
        specific_value: any = None,
        overwrite_raster: bool = False,
        silent: bool = True,
    ) -> np.ndarray:

        print("Check for existing file...")
        if not self.main.overwrite_check(raster_fn, silent, overwrite_raster):
            return rio.open(raster_fn).read(1)
        else:
            with rio.open(raster_fn, "w+", **self.main.r_meta) as out:
                out_arr = out.read(1)
                if value_column:
                    shapes = (
                        (geom, value)
                        for geom, value in zip(gdf.geometry, gdf[value_column])
                    )
                if specific_value:
                    shapes = ((geom, specific_value) for geom in gdf.geometry)

                burned = features.rasterize(
                    shapes=shapes, fill=0, out=out_arr, transform=out.transform
                )
                out.write_band(1, burned)

            return out_arr

    def selection_overlay_raster(
        self,
        overlay_type: Literal["general", "restriction"],
        restriction: str = "res",
        energy: str = None,
        overwrite_lq: bool = False,
        overwrite_overlay: bool = False,
        overwrite_ac_raster: bool = False,
    ):
        ac_list = []
        overlay_type = self.main.check_input(
            input_v=overlay_type,
            input_list=["general", "restriction"],
            name="Overlay Type",
            include_all=False,
            convert_to_str=True,
        )
        if overlay_type == "general":
            ac_list = self.main.valid_ac
            save_fn = f"{self.main.outpaths['raster']}{self.main.short}_overlay.tif"
            raster_out = self.create_overlay_raster_full(
                ac_list=ac_list,
                save_fn=save_fn,
                overwrite_lq=overwrite_lq,
                overwrite_overlay=overwrite_overlay,
                overwrite_ac_raster=overwrite_ac_raster,
            )
            return raster_out

        if overlay_type == "restriction":
            restriction = self.main.check_input(
                input_v=restriction,
                input_list=self.main.key_list_restrictions,
                name="Restriction",
                convert_to_str=True,
            )
            # If Nothing was selected, all energy types will be chosen
            if energy == None:
                energy = self.main.energy
            energy = self.main.check_input(
                input_v=energy,
                input_list=self.main.energy,
                name="Energy",
                convert_to_str=True,
            )
            ac_list.extend(self.main.area_codes[energy][restriction])
            save_fn = f"{self.main.outpaths['raster']}{self.main.short}_{energy}_{restriction}_overlay.tif"
            raster_out = self.create_overlay_raster_full(
                ac_list=ac_list,
                save_fn=save_fn,
                overwrite_lq=overwrite_lq,
                overwrite_overlay=overwrite_overlay,
                overwrite_ac_raster=overwrite_ac_raster,
            )
            return raster_out
        # Just an idea, if we want to add custom layers to the overlay
        # if overlay_type == "other":
        #     ac_list = self.check_input(
        #         input_v=ac_list,
        #         input_list=self.valid_ac,
        #         name="Overlay AC",
        #         ask_again=True,
        #         silent=True,
        #     )
        #     save_fn = (
        #         f"{self.outpaths['raster']}{self.short}_{self.temp_save}_overlay.tif"
        #     )
        #     self.temp_save += 1
        #     raster_out = self.create_overlay_raster_full(
        #         ac_list=ac_list,
        #         save_fn=save_fn,
        #         overwrite_lq=overwrite_lq,
        #         overwrite_overlay=overwrite_overlay,
        #         overwrite_ac_raster=overwrite_ac_raster,
        #     )
        #     return raster_out

    def create_overlay_raster_full(
        self,
        save_fn: str,
        ac_list: List[int],  # If List: ["all"], all valid ac will be used
        overwrite_lq: bool = False,
        overwrite_overlay: bool = False,
        overwrite_ac_raster: bool = False,
        silent: bool = True,
    ):

        raster_dict = {}

        print("Check for existing merged file...")
        if not self.main.overwrite_check(save_fn, silent, overwrite_overlay):
            return rio.open(save_fn).read(1)

        shp_lq = self.main.create_lq_instance.create_full_lq(
            True, False, False, overwrite_full_lq=overwrite_lq, silent=silent
        )

        for ac in ac_list:
            temp_shp = shp_lq.loc[shp_lq["AREA_CODE"] == ac]
            raster_fn = (
                f"{self.main.outpaths['raster']}{self.main.short}_{ac}_raster.tif"
            )
            print(f"\nCreating raster for {ac}...")
            raster_ac = self.shape_to_raster(
                gdf=temp_shp,
                value_column="AREA_CODE",
                raster_fn=raster_fn,
                overwrite_raster=overwrite_ac_raster,
                silent=silent,
            )

            raster_bool = raster_ac > 0
            raster = raster_bool.astype("float32")
            raster_dict[ac] = raster

        print("Rasterizing complete.\n")
        raster_overlay = raster_dict[ac_list[0]]
        raster_overlay.fill(0)

        for ac in ac_list:
            raster_overlay = raster_overlay + raster_dict[ac]

        # Applying mask of aoi
        aoi_mask = self.aoi_mask()
        raster_overlay = np.where(aoi_mask == 0, np.nan, raster_overlay)

        print("Saving overlay raster...")
        with rio.open(save_fn, "w+", **self.main.r_meta) as raster_out:
            raster_out.write(raster_overlay.astype(rio.float32), 1)

        print(
            "Overlay raster saved. Operation complete\n"
            + "\n-----------------------------------------------------------------\n\n"
        )

        return raster_overlay
