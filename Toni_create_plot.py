### Not done yet!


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


class Plotting:
    def __init__(self, main: "LQ") -> None:
        self.main = main

    def subplot(self) -> Union[mpl.figure.Figure, mpl.axes._axes.Axes]:
        self.fig, self.ax = plt.subplots(figsize=(10, 10))
        return self.fig, self.ax

    def plot_aoi(self) -> None:
        aoi = gpd.read_file(self.main.filepaths["aoi"])
        color = "black"
        lw = 1.5
        aoi.plot(color="none", lw=lw, edgecolor=color, ax=self.ax, zorder=5)
        handle = mpl.patches.Patch(
            color=color, lw=lw, fill=False, label=f"{self.main.region}"
        )
        self.handles_aoi.append(handle)

    def plot_aoi_county(self) -> None:
        aoi = gpd.read_file(self.main.filepaths["aoi_county"])
        color = "black"
        lw = 1.5
        aoi.plot(color="none", lw=lw, edgecolor=color, ax=self.ax, zorder=5)
        handle = mpl.patches.Patch(
            color=color,
            lw=lw,
            fill=False,
            label=self.main.translations[self.main.language]["map"]["county"],
        )
        self.handles_aoi.append(handle)

    def plot_exc(self) -> None:
        exc = gpd.read_file(self.main.filepaths["exc"])
        exc = exc.to_crs(self.main.crs)
        color = "grey"
        lw = 0
        alpha = 1
        exc.plot(color=color, lw=lw, alpha=alpha, ax=self.ax, zorder=4)
        handle = mpl.patches.Patch(
            color=color,
            lw=lw,
            fill=True,
            alpha=alpha,
            label=self.main.translations[self.main.language]["map"]["exc"],
        )
        self.handles_aoi.append(handle)

    def plot_wind_zones(self) -> None:
        wind = gpd.read_file(self.main.filepaths["wind_zones"])
        color = "#1B58E9"
        lw = 1.25
        hatch = "///"
        alpha = 1
        wind.plot(
            color="none",
            hatch=hatch,
            lw=lw,
            edgecolor=color,
            alpha=alpha,
            ax=self.ax,
            zorder=6,
        )
        handle = mpl.patches.Patch(
            color=color,
            hatch=hatch,
            lw=lw,
            fill=False,
            alpha=alpha,
            label=self.main.translations[self.main.language]["map"]["wind zones"],
        )
        self.handles.append(handle)

    def plot_wea(self) -> None:
        wea = gpd.read_file(self.main.filepaths["wea"])
        wea = wea.to_crs(self.main.crs)
        color = "red"
        ms = 0.95
        m = "o"
        alpha = 0.75
        lw = 1.25
        wea.plot(
            color=color,
            ax=self.ax,
            marker=m,
            markersize=ms,
            alpha=alpha,
            path_effects=[
                path_effects.Stroke(linewidth=lw, foreground="black"),
                path_effects.Normal(),
            ],
            zorder=12,
        )
        handle = mlines.Line2D(
            [],
            [],
            color=color,
            marker=m,
            linestyle="None",
            markersize=10,
            label=self.main.translations[self.main.language]["map"]["wea"],
        )
        self.handles.append(handle)

    def plot_cities(self) -> None:
        cities = gpd.read_file(self.main.filepaths["cities"])
        cities = cities.to_crs(self.main.crs)
        color = "black"
        lw = 3
        ms = 10
        cities.plot(
            color=color,
            ax=self.ax,
            markersize=ms,
            path_effects=[
                path_effects.Stroke(linewidth=lw, foreground="white"),
                path_effects.Normal(),
            ],
            zorder=7,
        )
        # get list of names and geometry for each point
        names = cities["name"].copy()
        geometries = cities["geometry"].copy()

        y_offset = 1000
        alpha = 0.8

        # plot labels for each point using their geometry
        for n, g in zip(names, geometries):
            xy = g.coords[0]
            self.ax.text(
                xy[0],
                (xy[1] + y_offset),
                n,
                ha="center",
                va="bottom",
                alpha=alpha,
                fontsize=self.main.fontsizes_lq_plots["city_labels"],
                path_effects=[
                    path_effects.Stroke(linewidth=lw, foreground="white"),
                    path_effects.Normal(),
                ],
                zorder=10,
            )

    def xy_labels_ticks(self) -> None:
        # remove y labels and ticks
        self.ax.set_ylabel("")
        self.ax.set_yticks([])
        self.ax.set_yticklabels([])

        # remove x labels and ticks
        self.ax.set_xlabel("")
        self.ax.set_xticks([])
        self.ax.set_xticklabels([])

    def north_arrow(self) -> None:
        # load a png image for the north arrow
        north_arrow_image = img.imread(self.main.fp_north_arrow)

        # create an inset axis based on the existing axis for placing the north arrow inside the plot
        if self.main.position_north_arrow == "lower right":
            ax_north = inset_axes(
                self.ax,
                width="5%",
                height="5%",
                loc="lower right",
                bbox_to_anchor=(-0.055, 0.06, 1, 1),
                bbox_transform=self.ax.transAxes,
            )
        if self.main.position_north_arrow == "upper right":
            ax_north = inset_axes(
                self.ax,
                width="5%",
                height="5%",
                loc="upper right",
                bbox_to_anchor=(-0.055, 0.015, 1, 1),
                bbox_transform=self.ax.transAxes,
            )
        if self.main.position_north_arrow == "lower left":
            ax_north = inset_axes(
                self.ax,
                width="5%",
                height="5%",
                loc="lower left",
                bbox_to_anchor=(0.055, 0.06, 1, 1),
                bbox_transform=self.ax.transAxes,
            )
        if self.main.position_north_arrow == "upper left":
            ax_north = inset_axes(
                self.ax,
                width="5%",
                height="5%",
                loc="upper left",
                bbox_to_anchor=(0.055, 0.015, 1, 1),
                bbox_transform=self.ax.transAxes,
            )

        ax_north.imshow(north_arrow_image)  # plot north arrow image on inset ax
        ax_north.axis("off")  # turn off all axes and ticks etc. for north arrow

    def inset_map(self) -> None:
        # create an inset axis for placing an overwiew map inside the plot
        if self.position_inset_map == "upper left":
            inset_map = inset_axes(
                self.ax,
                width="17.5%",
                height="17.5%",
                loc="upper left",
                bbox_to_anchor=(-0.0225, 0.015, 1, 1),
                bbox_transform=self.ax.transAxes,
            )
        if self.position_inset_map == "upper right":
            inset_map = inset_axes(
                self.ax,
                width="17.5%",
                height="17.5%",
                loc="upper right",
                bbox_to_anchor=(-0.0225, 0.015, 1, 1),
                bbox_transform=self.ax.transAxes,
            )
        if self.position_inset_map == "lower left":
            inset_map = inset_axes(
                self.ax,
                width="17.5%",
                height="17.5%",
                loc="lower left",
                bbox_to_anchor=(0.0225, 0.015, 1, 1),
                bbox_transform=self.ax.transAxes,
            )
        if self.position_inset_map == "lower right":
            inset_map = inset_axes(
                self.ax,
                width="17.5%",
                height="17.5%",
                loc="lower right",
                bbox_to_anchor=(0.0225, 0.015, 1, 1),
                bbox_transform=self.ax.transAxes,
            )

        ger_shp = gpd.read_file(self.main.fp_shape_ger)
        ger_shp.plot(color="none", linewidth=0.5, edgecolor="k", ax=inset_map)

        aoi_shp = gpd.read_file(self.main.filepaths["aoi"])
        aoi_shp = aoi_shp.to_crs(ger_shp.crs)
        aoi_shp.plot(facecolor="red", linewidth=0, ax=inset_map)

        inset_map.set_xticks([])
        inset_map.set_yticks([])

        # Set the linewidth and color of the inset frame
        for spine in inset_map.spines.values():
            spine.set_linewidth(1)  # Set the desired linewidth here
            spine.set_edgecolor("black")  # Set the desired color here

    def change_position(self, variable: str = None, new_position: str = None):
        # Change the position of either norht arrow or inset map to customise map

        position_list = ["upper right", "upper left", "lower right", "lower left"]

        variable = self.main.check_input(
            input_v=variable,
            input_list=["north arrow", "inset map"],
            name="Variable",
            include_all=False,
        )
        if variable == "north arrow":
            old_position = self.main.position_north_arrow
        if variable == "inset map":
            old_position = self.position_inset_map

        print(f"Current position for {variable}: {old_position}")
        valid_list = [i for i in position_list if i != old_position]

        new_position = self.main.check_input(
            input_v=new_position,
            input_list=valid_list,
            name=variable,
            include_all=False,
        )
        if variable == "north arrow":
            self.main.position_north_arrow = new_position
        else:
            self.position_inset_map = new_position

    def change_dpi(self, new_dpi: int = None):
        if new_dpi == None:
            new_dpi = input(
                f"Please enter the new dpi for plots. The current dpi is {self.main.dpi}."
            )
        print(f"Changed dpi from {self.main.dpi} to {new_dpi}.")
        self.main.dpi = new_dpi

    def tick_frequencies(
        self, v_min: any, v_max: any, step_major: any, count_minor: int = None
    ):
        major_list = []
        minor_list = []
        if count_minor is not None and count_minor != 0:
            major_minor_dis = step_major / (count_minor + 1)

        v_min_int = int(v_min)
        # major_list.append(v_min_int)

        v_max_int = v_max
        # Adds 1 to v_max if v_max is a float
        if not isinstance(v_max, int):
            v_max_int = math.ceil(v_max)

        count = v_min_int
        while count <= v_max_int:
            if count % step_major == 0:
                major_list.append(count)
                # If minor ticks are desired and count is not the last major tick, add minor ticks
                if count_minor and count != v_max_int:
                    count_m = count
                    for i in [*range(count_minor)]:
                        count_m = count_m + major_minor_dis
                        minor_list.append(round(count_m, 2))
                    count += step_major
                else:
                    count = count + 1
            else:
                count = count + 1

        if v_max_int not in major_list:
            major_list.append(v_max_int)

        return major_list, minor_list

    def colorbar(
        self, raster_type: Literal["suitability", "overlay_general", "overlay_res"]
    ) -> None:
        norm = mpl.colors.Normalize(
            vmin=self.minval, vmax=self.maxval
        )  # set colorbar range from 0 to 100
        label = self.main.translations[self.main.language]["map_raster"]["colorbar"][
            raster_type
        ]
        borderpad = -3
        pad = 10

        self.cbax = inset_axes(
            self.ax,
            width="100%",
            height="2.5%",
            loc="lower center",
            borderpad=borderpad,
        )

        self.cbar = self.fig.colorbar(
            mpl.cm.ScalarMappable(norm=norm, cmap=self.main.cmap),
            cax=self.cbax,
            orientation="horizontal",
            label=label,
        )

        # Manually set the tick positions
        major_ticks, minor_ticks = self.tick_frequencies(
            self.main.minval,
            self.main.maxval,
            (self.minval + (self.main.maxval - self.main.minval) / 2),
            1,
        )
        self.cbar.set_ticks(major_ticks)
        self.cbar.set_ticks(minor_ticks, minor=True)

        self.cbax.tick_params(
            which="major",
            labelsize=self.main.fontsizes_lq_plots["colorbar_ticks"],
            length=7,
            width=1,
        )
        self.cbax.tick_params(
            which="minor",
            labelsize=8,
            length=4,
            width=1,
        )

        self.cbar.set_label(
            label, fontsize=self.main.fontsizes_lq_plots["colorbar_label"], labelpad=pad
        )

        # Set the linewidth and color of the colorbar frame
        for spine in self.cbax.spines.values():
            spine.set_linewidth(1)  # Set the desired linewidth here
            spine.set_edgecolor("black")  # Set the desired edge color here

    def scalebar(self) -> None:
        # Create a FontProperties object with the desired fontsize
        font_properties = {"size": self.main.fontsizes_lq_plots["scalebar"]}

        # add a scalebar
        scalebar = ScaleBar(
            dx=1,
            location="lower right",
            box_alpha=1,
            scale_loc="top",
            font_properties=font_properties,
        )
        self.ax.add_artist(scalebar)

    def annotate_crs(self) -> None:
        alpha = 0.8
        self.ax.text(
            0.0225,
            0,
            f"{self.main.crs_name}",
            # + "\n\n© Lukas Greßhake 2024",
            alpha=alpha,
            fontsize=self.main.fontsizes_lq_plots["crs_annotate"],
            transform=self.ax.transAxes,
        )

    def add_legend(
        self, form: Literal["raster", "shapefile"], LQ: bool = False
    ) -> None:
        # Add the legend to the plot for the shapefiles, handles created above in function
        legend_handles = self.handles
        legend_title = self.main.translations[self.main.language]["map"]["legend"]
        if form == "raster":
            legend1 = self.cbax.legend(
                handles=self.handles_aoi,
                title=self.main.translations[self.main.language]["map"]["aoi"],
                title_fontsize=self.main.fontsizes_lq_plots["legend"],
                bbox_to_anchor=(0, -10),
                loc="lower left",
                alignment="left",
                frameon=False,
                fontsize=self.main.fontsizes_lq_plots["legend"],
                ncol=2,
            )

        if form == "shapefile":
            length = len(legend_handles)

            if LQ != True:
                if length < 4:
                    legend_aoi = plt.legend(
                        handles=self.handles_aoi,
                        title=self.main.translations[self.main.language]["map"]["aoi"],
                        title_fontsize=self.main.fontsizes_lq_plots["legend"],
                        bbox_to_anchor=(1, 0),
                        loc="upper right",
                        alignment="left",
                        frameon=False,
                        fontsize=self.main.fontsizes_lq_plots["legend"],
                    )

                    legend1 = self.ax.legend(
                        handles=legend_handles,
                        title=legend_title,
                        title_fontsize=self.main.fontsizes_lq_plots["legend"],
                        alignment="left",
                        bbox_to_anchor=(0, 0),
                        loc="upper left",
                        frameon=False,
                        fontsize=self.main.fontsizes_lq_plots["legend"],
                    )
                    self.ax.add_artist(legend_aoi)

                else:
                    legend_shp = self.fig.legend(
                        handles=legend_handles,
                        title=legend_title,
                        title_fontsize=self.main.fontsizes_lq_plots["legend"],
                        bbox_to_anchor=(0.9, 0.99),
                        alignment="left",
                        loc="upper left",
                        frameon=False,
                        fontsize=self.main.fontsizes_lq_plots["legend"],
                    )

                    self.ax.legend(
                        handles=self.handles_aoi,
                        title=self.main.translations[self.main.language]["map"]["aoi"],
                        title_fontsize=self.main.fontsizes_lq_plots["legend"],
                        alignment="left",
                        bbox_to_anchor=(0, 0),
                        loc="upper left",
                        frameon=False,
                        fontsize=self.main.fontsizes_lq_plots["legend"],
                        ncol=2,
                    )

                    self.fig.gca().add_artist(legend_shp)

            else:
                if length <= 20:
                    self.fig.legend(
                        handles=legend_handles,
                        title=legend_title,
                        title_fontsize=self.main.fontsizes_lq_plots["legend"],
                        alignment="left",
                        bbox_to_anchor=(0.88, 0.88),
                        loc="upper left",
                        frameon=False,
                        fontsize=self.main.fontsizes_lq_plots["legend"],
                    )
                else:
                    self.fig.legend(
                        handles=legend_handles,
                        title=legend_title,
                        title_fontsize=self.main.fontsizes_lq_plots["legend"],
                        alignment="left",
                        bbox_to_anchor=(0.88, 0.88),
                        loc="upper left",
                        frameon=False,
                        fontsize=self.main.fontsizes_lq_plots["legend"],
                        ncol=2,
                    )

                legend_aoi = self.fig.legend(
                    handles=self.handles_aoi,
                    title=self.main.translations[self.main.language]["map"]["aoi"],
                    title_fontsize=self.main.fontsizes_lq_plots["legend"],
                    bbox_to_anchor=(0.88, 1),
                    alignment="left",
                    loc="upper left",
                    frameon=False,
                    fontsize=self.main.fontsizes_lq_plots["legend"],
                )
                self.fig.gca().add_artist(legend_aoi)

    def plot_raster(self, raster: np.ndarray):
        if type(raster) != np.ndarray:
            raster = np.array(raster.GetRasterBand(1).ReadAsArray())

        self.maxval = np.nanmax(raster).astype(float)
        self.minval = np.nanmin(raster).astype(float)

        # plot the raster file as an image
        self.ax.imshow(
            raster,
            # left, right, bottom, top
            extent=[self.main.xmin, self.main.xmax, self.main.ymin, self.main.ymax],
            cmap=self.main.cmap,
            vmin=0,
            vmax=self.maxval,
        )  # apply colormap and range to raster

    def plot_shp(
        self,
        shp: gpd.GeoDataFrame,
        order_list: list[str] = None,
        plot_type: str = ["general", "restriction"],
    ) -> None:

        lw = 0

        if order_list == None:
            order_list = self.main.valid_ac

        if plot_type == "general":
            for ac in order_list:
                if ac in [*shp["AREA_CODE"]]:
                    row_color = self.main.cc_dict[ac]
                    row_shp = shp.loc[shp["AREA_CODE"] == ac]
                    if type(row_color) == float:
                        if math.isnan(row_color):
                            row_color = "black"
                            print(
                                f"Warning: Row color for {ac} in excel-sheet is empty! Color set to black.\n"
                            )
                    row_shp.plot(
                        color=row_color, ax=self.ax, lw=lw, zorder=1, alpha=0.9
                    )
                    handle = mpl.patches.Patch(
                        color=row_color,
                        lw=1,
                        fill=True,
                        label=textwrap.fill(self.main.ac_names_dict[ac], width=25),
                    )
                    self.handles.append(handle)

        if plot_type == "restriction":
            shp_status = [*shp["status"]]
            for r in shp_status:
                if r == "excluded":
                    row_color = "red"
                    z_order = 1
                if r == "restricted":
                    row_color = "yellow"
                    z_order = 2
                if r == "potentially free":
                    row_color = "green"
                    z_order = 3

                row_shp = shp.loc[shp["status"] == r]
                row_shp.plot(color=row_color, ax=self.ax, lw=lw, zorder=z_order)
                handle = mpl.patches.Patch(
                    color=row_color,
                    lw=1,
                    fill=True,
                    label=textwrap.fill(
                        self.main.translate("map_restriction", r), width=25
                    ),
                )
                self.handles.append(handle)

    def set_title(
        self,
        form: Literal["shapefile", "raster"],
        plot_type: Literal["general", "restriction"] = None,
        energy: str = None,
        restriction: str = None,
        LQ: str = None,
        LS: str = None,
        AC: str = None,
        ac_list: bool = False,
    ):
        translation_vars = {"region": self.main.region}

        if form == "raster":
            label_title = "map_raster"
            if plot_type == "general":
                title_name = "title_gen"
            if plot_type == "restriction":
                title_name = "title_res"
                translation_vars["energy_name"] = self.main.energy_dict[energy]

        if form == "shapefile":
            if energy != None:
                # Set variables for restriction Shapes-titles
                if restriction != None:
                    label_title = "map_restriction"
                    title_name = "title"
                    translation_vars["energy_name"] = self.main.energy_dict[energy]

            # Title for general shapefiles
            if any(i is not None for i in [LQ, LS, AC]):
                label_title = "map_lq"

            # Set variables for Shapes-titles
            if ac_list != None:
                title = self.main.region
            else:
                if LQ != None:
                    if LQ == "LQ":
                        title_name = "title_generic"
                    else:
                        title_name = "title_lq"
                        LQ_Text = self.main.lq_names_dict[LQ]
                        translation_vars["LQ_Text"] = LQ_Text
                if LS != None:
                    title_name = "title_ls"
                    LS_Text = self.main.ls_names_dict[LS]
                    translation_vars["LS_Text"] = LS_Text
                if AC != None:
                    title_name = "title_shp"
                    AC_Text = self.main.ac_names_dict[int(AC)]
                    translation_vars["AC_Text"] = AC_Text

        # Generate title
        title = textwrap.fill(
            self.main.translate(label_title, title_name, **translation_vars), width=45
        )

        self.ax.set_title(
            title, loc="center", size=self.main.fontsizes_lq_plots["title"], pad=30
        )

    def save_fig(self, save_fn):
        self.main.check_existing_directory(save_fn)
        plt.savefig(save_fn, dpi=self.main.dpi, bbox_inches="tight")

    def plot(
        self,
        form: Literal["raster", "shapefile"],
        plot_type: Literal["general", "restriction"] = None,
        energy: str = None,  # Can be used for raster and shapeile restriction
        shp: gpd.GeoDataFrame = None,
        restriction: str = None,  # Can be used for raster and shapefile restriction
        LQ: str = None,
        LS: str = None,
        AC: str = None,  # Can be used for raster and shapefile general
        ac_list: list[str] = None,
        LQ_check: bool = False,
        language: str = "de",
        save: bool = False,
        save_fn: str = None,
    ):
        self.handles = (
            []
        )  # Reset handles at the start of each plot (otherwise the legend handles pile up for consecutive plot calls)
        self.handles_aoi = []
        start_time = time.perf_counter()

        # Plot layout with general maps

        self.subplot()

        if form == "raster":
            raster_to_plot = self.main.create_raster_instance.selection_overlay_raster(
                overlay_type=plot_type,
                restriction=restriction,
                energy=energy,
                # ac_list=AC,
            )
            print(type(raster_to_plot))
            # plot raster as image
            self.plot_raster(raster_to_plot)
            # add colorbar
            self.colorbar(plot_type)
            # set title for plot
            self.set_title(
                form=form,
                plot_type=plot_type,
                energy=energy,
                restriction=restriction,
            )

        if form == "shapefile":
            if plot_type == "general":
                self.plot_shp(shp=shp, plot_type=plot_type)
                self.set_title(form=form, LQ=LQ, LS=LS, AC=AC, ac_list=ac_list)
            if plot_type == "restriction":
                self.plot_shp(shp=shp, plot_type=plot_type)
                self.set_title(form=form, energy=energy, restriction=restriction)
                print("restriction")

        # plot excluded areas and aoi shapefile
        self.plot_aoi()
        # plot the excluded areas (built up areas, water bodies, relief)
        self.plot_exc()
        # plot capital cities of counties
        self.plot_cities()
        # add legend
        self.add_legend(form=form, LQ=LQ_check)
        # remove ticks and labels of map
        self.xy_labels_ticks()
        if self.position_inset_map == self.main.position_north_arrow:
            print(
                f"The positions for north arrow and inset map are the same: {self.position_inset_map}"
            )
            self.change_position()
        # add north arrow as image
        self.north_arrow()
        # add scalebar
        self.scalebar()
        # add crs annotation as text

        # add inset map with germany overview
        self.inset_map()

        # remove spines from map layout
        self.ax.spines[:].set_visible(False)

        if save:
            if save_fn != None:
                self.save_fig(save_fn)
            else:
                self.save_fig(self.main.outpaths_maps["temp"] + "temp_map.png")

        plt.show()

        end_time = time.perf_counter()
        print(f"plot completed in {end_time - start_time:0.2f} seconds")

    # def plot_naked(self, energy: str, save: bool = False):
    #     self.read_raster(energy)
    #     self.subplot()

    #     # plot raster as image
    #     self.plot_raster()

    #     # plot excluded areas and aoi shapefile
    #     self.plot_aoi()

    #     # remove spines from map layout
    #     self.ax.spines[:].set_visible(False)

    #     # remove ticks and labels of map
    #     self.xy_labels_ticks()

    #     self.save_fig(save=save)

    def plotting_general(
        self,
        LQ: list[str] = None,
        LS: list[str] = None,
        AC: list[str, int] = None,
        acs_in_one: bool = False,
        direction: str = None,
        all: bool = False,
        save: bool = False,
        overwrite_ls: bool = False,
        overwrite_full_lq: bool = False,
        overwrite_all: bool = False,
        silent: bool = True,
    ):
        plot_type = "general"
        # General shapefile plot
        print('Chosen type for shapefile is "general".\n')
        print("Checking selection.")

        # If no direction has been selected, set it to none
        if direction == None:
            direction = "none"

        lq_list, ls_list, ac_list = self.selection(
            direction=direction, LQ=LQ, LS=LS, AC=AC, all=all
        )
        print(f"lq_list = {lq_list}\nls_list = {ls_list}\nac_list = {ac_list}\n")
        print(f"Check if shapefile LQ.geojson already exists.")
        shp = self.create_lq_instance.create_full_lq(
            silent=silent,
            overwrite_full_lq=overwrite_full_lq,
            overwrite_ls=overwrite_ls,
            overwrite_all=overwrite_all,
            to_return=True,
            plotter=False,
        )
        print("Check complete \n------------------------------\n\nStart plotting")
        if lq_list != None:
            for i in lq_list:
                if i == "LQ":
                    print("Plotting LQ\n")
                    save_fn = self.outpaths_maps["lq"] + self.short + "_LQ_map.png"
                    self.plot(
                        form="shapefile",
                        plot_type=plot_type,
                        shp=shp,
                        LQ=i,
                        LQ_check=True,
                        save=save,
                        save_fn=save_fn,
                    )
                else:
                    print(f"Plotting LQ: {i}\n")
                    save_fn = (
                        self.outpaths_maps["lq"] + self.short + "_" + i + "_map.png"
                    )
                    temp_shp = shp.loc[shp["LQ_TEXT"] == i]
                    self.plot(
                        form="shapefile",
                        plot_type=plot_type,
                        shp=temp_shp,
                        LQ=i,
                        LQ_check=True,
                        save=save,
                        save_fn=save_fn,
                    )
        if ls_list != None:
            for i in ls_list:
                print(f"Plotting LS: {i}")
                save_fn = self.outpaths_maps["ls"] + self.short + "_" + i + "_map.png"
                temp_shp = shp.loc[shp["LS_TEXT"] == i]
                self.plot(
                    form="shapefile",
                    plot_type=plot_type,
                    shp=temp_shp,
                    LS=i,
                    save=save,
                    save_fn=save_fn,
                )
        if ac_list != None:
            ac_list = [int(i) for i in ac_list]
            if acs_in_one == True:
                temp_shp = shp.query("AREA_CODE in @ac_list")
                print(ac_list)
                print(temp_shp)
                save_fn = "temp_map.png"
                self.plot(
                    form="shapefile",
                    plot_type=plot_type,
                    shp=temp_shp,
                    ac_list=ac_list,
                    save=save,
                    save_fn=save_fn,
                )

            else:
                for i in ac_list:
                    print(f"Plotting AREA_CODE: {i}")
                    save_fn = (
                        self.outpaths_maps["ac"]
                        + self.short
                        + "_"
                        + str(i)
                        + "_map.png"
                    )
                    temp_shp = shp.loc[shp["AREA_CODE"] == i]
                    self.plot(
                        form="shapefile",
                        plot_type=plot_type,
                        shp=temp_shp,
                        AC=i,
                        save=save,
                        save_fn=save_fn,
                    )

    def plotting_restriction(
        self,
        energy: list[str] = None,
        restriction: list[str] = None,
        all: bool = False,
        save: bool = False,
        overwrite_all: bool = False,
        overwrite_merged: bool = False,
    ):
        plot_type = "restriction"
        # Checking selection for restrictions
        if all == False:
            restriction_list = [*self.restrictions_dict.keys(), "complete", "all"]
            if type(restriction) != list:
                restriction = self.check_input(
                    input_v=restriction,
                    input_list=restriction_list,
                    name="restriction",
                )
        else:
            restriction = [*self.restrictions_dict.keys(), "complete"]

        # Checking if restriction files exist and plotting
        for e in energy:
            shp_name = f"{e}_restriction_map.geojson"
            save_fn = self.outpaths["shapes_restriction"] + self.short + "_" + shp_name
            print("Check if file exists")
            shp = self.create_restrictions_instance.merge_full_restriction_map(
                energy=e,
                silent=True,
                overwrite_merged=overwrite_merged,
                overwrite_all=overwrite_all,
                plotter=False,
            )
            print("Check complete")

            for r in restriction:
                print(f"\nStart plotting {r} for energy {e}.")
                if r == "complete":
                    save_fn = (
                        self.outpaths_maps["restriction"]
                        + self.short
                        + "_"
                        + e
                        + "_full_restriction_map.png"
                    )
                    self.plot(
                        form="shapefile",
                        plot_type=plot_type,
                        restriction=r,
                        shp=shp,
                        energy=e,
                        save=save,
                        save_fn=save_fn,
                    )
                else:
                    temp_shp = shp.loc[shp["status"] == self.restrictions_dict[r]]
                    save_fn = (
                        self.outpaths_maps["restriction"]
                        + self.short
                        + "_"
                        + e
                        + "_"
                        + r
                        + "_restriction_map.png"
                    )
                    self.plot(
                        plot_type=plot_type,
                        shp=temp_shp,
                        restriction=r,
                        energy=e,
                        save=save,
                        save_fn=save_fn,
                    )

    # Plotting-function for GUI
    def start_plotting(
        self,
        form: Literal["raster", "shapefile"] = None,
        plot_type: Literal["general", "restriction"] = None,
        LQ: list[str] = None,
        LS: list[str] = None,
        AC: list[int] = None,
        acs_in_one: bool = False,
        direction: str = None,
        restriction: Literal["exc", "res", "free"] = None,
        energy: list[str] = None,
        all: bool = False,
        overwrite_ls: bool = False,
        overwrite_full_lq: bool = False,
        overwrite_all: bool = False,
        overwrite_merged: bool = False,
        save: bool = None,
        silent: bool = True,
    ):
        form = self.check_input(
            input_v=form,
            input_list=["raster", "shapefile"],
            name="form",
            include_all=False,
            convert_to_str=True,
        )

        plot_type = self.check_input(
            input_v=plot_type,
            input_list=["general", "restriction"],
            name="Type",
            include_all=False,
            convert_to_str=True,
        )

        # Plotting raster
        if form == "raster":
            self.plot(
                form=form,
                plot_type=plot_type,
                energy=energy,
                restriction=restriction,
                save=save,
            )

        # Plotting shapefiles
        if form == "shapefile":
            if save == None:
                save_str = self.check_input(
                    input_v=save,
                    input_list=["y", "n"],
                    name="save",
                    include_all=False,
                    convert_to_str=True,
                    question="Do you want to save the plots? (y/n)",
                )
                if save_str == "y":
                    save = True
                else:
                    save = False
            # Plotting general shapefiles
            if plot_type == "general":
                self.plotting_general(
                    LQ=LQ,
                    LS=LS,
                    AC=AC,
                    acs_in_one=acs_in_one,
                    direction=direction,
                    all=all,
                    save=save,
                    overwrite_full_lq=overwrite_full_lq,
                    overwrite_ls=overwrite_ls,
                    overwrite_all=overwrite_all,
                    silent=silent,
                )

            # Plotting restriction shapefiles
            if plot_type == "restriction":
                if all == True:
                    energy = self.energy
                else:
                    energy = self.check_input(
                        input_v=energy,
                        input_list=self.energy,
                        name="energy",
                        ask_again=True,
                    )

                    if type(energy) != list:
                        energy = [energy]
                self.plotting_restriction(
                    all=all,
                    energy=energy,
                    restriction=restriction,
                    save=save,
                    overwrite_all=overwrite_all,
                    overwrite_merged=overwrite_merged,
                )

        print(
            "\n\nPlotting complete."
            + "\n-----------------------------------------------------------------\n\n"
        )
