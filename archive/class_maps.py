# -*- coding: utf-8 -*-
"""
Created on Tue May 14 15:28:33 2024

@author: gresshlu
"""

import string
import rasterio as rio
from rasterio.plot import plotting_extent
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib as mpl
import seaborn as sns
import numpy as np
import time
import os
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
from matplotlib_scalebar.scalebar import ScaleBar
import matplotlib.image as img
import matplotlib.patheffects as path_effects
import matplotlib.lines as mlines
from typing import Dict, Union, Tuple
import textwrap

sns.set_theme(font_scale=1.5, style="white")

from class_raster import Raster


class Maps(Raster):
    """class for plotting maps from raster files"""

    fp_north_arrow = "X:/SmartArea/python/gis_source/north_arrow.png"
    fp_shape_ger = "X:/SmartArea/python/gis_source/ger.shp"
    cmap = "RdYlGn"

    fontsizes_map = {
        "title": 20,
        "suptitle": 22,
        "legend": 16,
        "colorbar_ticks": 16,
        "colorbar_label": 16,
        "scalebar": 16,
        "crs_annotate": 9,
        "city_labels": 16,
    }

    # Muss noch geändert werden!
    label_set = "map"

    def __init__(
        self,
        filepaths: Dict[str, str],
        region: str,
        short: str,
        crs: str,
        crs_name: str,
        outpaths: Dict[str, str],
        slices=None,
    ):
        super().__init__(filepaths, region, short, crs, outpaths, slices=None)
        self.crs_name = crs_name
        self.minval = None
        self.maxval = None
        self.language = "en"

    def read_raster(
        self, energy: str
    ) -> Union[np.ndarray, Tuple[float, float, float, float], float, float]:
        if energy not in self.energy:
            raise ValueError(
                f"Invalid value for energy: {energy}.\n\nExpected one of {self.energy}"
            )

        if energy == "wind":
            with rio.open(self.filepaths["raster_wind"]) as src:
                self.raster = src.read(1)
        if energy == "pv":
            with rio.open(self.filepaths["raster_pv"]) as src:
                self.raster = src.read(1)

        self.bounds = plotting_extent(src)
        self.maxval = np.nanmax(self.raster).astype(float)
        self.minval = np.nanmin(self.raster).astype(float)

        return self.raster, self.bounds, self.maxval, self.minval

    def subplot(self) -> Union[mpl.figure.Figure, mpl.axes._axes.Axes]:
        self.fig, self.ax = plt.subplots(figsize=(10, 10))
        return self.fig, self.ax

    def plot_aoi(self) -> None:
        aoi = gpd.read_file(self.filepaths["aoi"])
        color = "black"
        lw = 1.5
        aoi.plot(color="none", lw=lw, edgecolor=color, ax=self.ax, zorder=5)
        handle = mpl.patches.Patch(
            color=color, lw=lw, fill=False, label=f"{self.region}"
        )
        self.handles_aoi.append(handle)

    def plot_aoi_county(self) -> None:
        aoi = gpd.read_file(self.filepaths["aoi_county"])
        color = "black"
        lw = 1.5
        aoi.plot(color="none", lw=lw, edgecolor=color, ax=self.ax, zorder=5)
        handle = mpl.patches.Patch(
            color=color,
            lw=lw,
            fill=False,
            label=self.translations[self.language]["map"]["county"],
        )
        self.handles_aoi.append(handle)

    def plot_exc(self) -> None:
        exc = gpd.read_file(self.filepaths["exc"])
        exc = exc.to_crs(self.crs)
        color = "grey"
        lw = 0
        alpha = 1
        exc.plot(color=color, lw=lw, alpha=alpha, ax=self.ax, zorder=4)
        handle = mpl.patches.Patch(
            color=color,
            lw=lw,
            fill=True,
            alpha=alpha,
            label=self.translations[self.language]["map"]["exc"],
        )
        self.handles_aoi.append(handle)

    def plot_wind_zones(self) -> None:
        wind = gpd.read_file(self.filepaths["wind_zones"])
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
            label=self.translations[self.language]["map"]["wind zones"],
        )
        self.handles.append(handle)

    def plot_wea(self) -> None:
        wea = gpd.read_file(self.filepaths["wea"])
        wea = wea.to_crs(self.crs)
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
            label=self.translations[self.language]["map"]["wea"],
        )
        self.handles.append(handle)

    def plot_cities(self) -> None:
        cities = gpd.read_file(self.filepaths["cities"])
        cities = cities.to_crs(self.crs)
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
                fontsize=self.fontsizes_map["city_labels"],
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
        north_arrow_image = img.imread(self.fp_north_arrow)

        # create an inset axis based on the existing axis for placing the north arrow inside the plot
        if self.short == "lauspree":
            ax_north = inset_axes(
                self.ax,
                width="5%",
                height="5%",
                loc="lower right",
                bbox_to_anchor=(-0.055, 0.06, 1, 1),
                bbox_transform=self.ax.transAxes,
            )
        if self.short == "ingo":
            ax_north = inset_axes(
                self.ax,
                width="5%",
                height="5%",
                loc="upper right",
                bbox_to_anchor=(-0.055, 0.015, 1, 1),
                bbox_transform=self.ax.transAxes,
            )

        ax_north.imshow(north_arrow_image)  # plot north arrow image on inset ax
        ax_north.axis("off")  # turn off all axes and ticks etc. for north arrow

    def inset_map(self) -> None:
        # create an inset axis for placing an overwiew map inside the plot
        inset_map = inset_axes(
            self.ax,
            width="17.5%",
            height="17.5%",
            loc="upper left",
            bbox_to_anchor=(-0.0225, 0.015, 1, 1),
            bbox_transform=self.ax.transAxes,
        )

        ger_shp = gpd.read_file(self.fp_shape_ger)
        ger_shp.plot(color="none", linewidth=0.5, edgecolor="k", ax=inset_map)

        aoi_shp = gpd.read_file(self.filepaths["aoi"])
        aoi_shp = aoi_shp.to_crs(ger_shp.crs)
        aoi_shp.plot(facecolor="red", linewidth=0, ax=inset_map)

        inset_map.set_xticks([])
        inset_map.set_yticks([])

        # Set the linewidth and color of the inset frame
        for spine in inset_map.spines.values():
            spine.set_linewidth(1)  # Set the desired linewidth here
            spine.set_edgecolor("black")  # Set the desired color here

    def colorbar(self) -> None:
        norm = mpl.colors.Normalize(
            vmin=0, vmax=100
        )  # set colorbar range from 0 to 100
        label = self.translations[self.language]["map"]["colorbar"]
        borderpad = -3
        pad = 10

        cbax = inset_axes(
            self.ax,
            width="100%",
            height="2.5%",
            loc="lower center",
            borderpad=borderpad,
        )

        self.cbar = self.fig.colorbar(
            mpl.cm.ScalarMappable(norm=norm, cmap=self.cmap),
            cax=cbax,
            orientation="horizontal",
            label=label,
        )

        # Manually set the tick positions
        self.cbar.set_ticks([0, 20, 40, 60, 80, 100])

        cbax.tick_params(
            which="major",
            labelsize=self.fontsizes_map["colorbar_ticks"],
            length=7,
            width=1,
        )
        cbax.tick_params(
            which="minor",
            labelsize=self.fontsizes_map["colorbar_ticks"],
            length=4,
            width=1,
        )

        self.cbar.set_label(
            label, fontsize=self.fontsizes_map["colorbar_label"], labelpad=pad
        )

        # Set the linewidth and color of the colorbar frame
        for spine in cbax.spines.values():
            spine.set_linewidth(1)  # Set the desired linewidth here
            spine.set_edgecolor("black")  # Set the desired edge color here

    def scalebar(self) -> None:
        # Create a FontProperties object with the desired fontsize
        font_properties = {"size": self.fontsizes_map["scalebar"]}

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
            f"{self.crs_name}",
            # + "\n\n© Lukas Greßhake 2024",
            alpha=alpha,
            fontsize=self.fontsizes_map["crs_annotate"],
            transform=self.ax.transAxes,
        )

    def add_legend(self, LQ: bool = False) -> None:
        # Add the legend to the plot for the shapefiles, handles created above in function
        legend_handles = self.handles
        legend_title = self.translations[self.language]["map"]["legend"]

        if LQ != True:
            if len(legend_handles) < 4:
                if len(legend_handles) < 2:
                    if self.short == "lauspree":
                        legend1 = plt.legend(
                            handles=legend_handles,
                            title=legend_title,
                            alignment="left",
                            loc="upper right",
                            frameon=False,
                            fontsize=self.fontsizes_map["legend"],
                        )
                    if self.short == "ingo":
                        legend1 = plt.legend(
                            handles=legend_handles,
                            title=legend_title,
                            alignment="left",
                            bbox_to_anchor=(0, 0),
                            loc="upper left",
                            frameon=False,
                            fontsize=self.fontsizes_map["legend"],
                        )
                    legend_aoi = self.ax.legend(
                        handles=self.handles_aoi,
                        title=self.translations[self.language]["map"]["aoi"],
                        bbox_to_anchor=(1, 0),
                        loc="upper right",
                        alignment="left",
                        frameon=False,
                        fontsize=self.fontsizes_map["legend"],
                    )
                    self.ax.add_artist(legend1)
                else:
                    legend_aoi = self.ax.legend(
                        handles=self.handles_aoi,
                        title=self.translations[self.language]["map"]["aoi"],
                        bbox_to_anchor=(1, 0),
                        loc="upper right",
                        alignment="left",
                        frameon=False,
                        fontsize=self.fontsizes_map["legend"],
                    )
                    if self.short == "lauspree":
                        legend1 = plt.legend(
                            handles=legend_handles,
                            title=legend_title,
                            alignment="left",
                            loc="upper right",
                            frameon=False,
                            fontsize=self.fontsizes_map["legend"],
                        )
                    if self.short == "ingo":
                        legend1 = plt.legend(
                            handles=legend_handles,
                            title=legend_title,
                            alignment="left",
                            bbox_to_anchor=(0, 0),
                            loc="upper left",
                            frameon=False,
                            fontsize=self.fontsizes_map["legend"],
                        )
                    self.ax.add_artist(legend_aoi)

            else:
                if self.short == "lauspree":
                    self.ax.legend(
                        handles=legend_handles,
                        title=legend_title,
                        alignment="left",
                        loc="upper right",
                        frameon=False,
                        fontsize=self.fontsizes_map["legend"],
                        ncol=2,
                    )
                if self.short == "ingo":
                    self.ax.legend(
                        handles=legend_handles,
                        title=legend_title,
                        alignment="left",
                        bbox_to_anchor=(0, 0),
                        loc="upper left",
                        frameon=False,
                        fontsize=self.fontsizes_map["legend"],
                        ncol=2,
                    )

                legend_aoi = self.fig.legend(
                    handles=self.handles_aoi,
                    title=self.translations[self.language]["map"]["aoi"],
                    bbox_to_anchor=(0.82, 0.99),
                    alignment="left",
                    loc="upper left",
                    frameon=False,
                    fontsize=self.fontsizes_map["legend"],
                )
                self.fig.gca().add_artist(legend_aoi)

        else:
            if len(legend_handles) <= 30:
                self.fig.legend(
                    handles=legend_handles,
                    title=legend_title,
                    alignment="left",
                    bbox_to_anchor=(0.88, 0.88),
                    loc="upper left",
                    frameon=False,
                    fontsize=self.fontsizes_map["legend"],
                )
            else:
                self.fig.legend(
                    handles=legend_handles,
                    title=legend_title,
                    alignment="left",
                    bbox_to_anchor=(0.88, 0.88),
                    loc="upper left",
                    frameon=False,
                    fontsize=self.fontsizes_map["legend"],
                    ncol=2,
                )

            legend_aoi = self.fig.legend(
                handles=self.handles_aoi,
                title=self.translations[self.language]["map"]["aoi"],
                bbox_to_anchor=(0.88, 1),
                alignment="left",
                loc="upper left",
                frameon=False,
                fontsize=self.fontsizes_map["legend"],
            )
            self.fig.gca().add_artist(legend_aoi)

    # 0.83, 0.1098

    def plot_raster(self):
        # plot the raster file as an image
        self.ax.imshow(
            self.raster,
            extent=self.bounds,  # use the bounds as extent for image plot
            cmap=self.cmap,
            vmin=0,
            vmax=100,
        )  # apply colormap and range to raster

    def set_title(
        self, energy: str = None, LQ: str = None, LS: str = None, AC: str = None
    ):
        language = self.language
        if energy != None:
            self.label_set = "map_all"
            if energy not in self.energy:
                raise ValueError(
                    f"Invalid value for energy: {energy}.\n\nExpected one of {self.energy}"
                )
            if energy == "wind" and language == "en":
                energy_name = "wind energy"
            if energy == "wind" and language == "de":
                energy_name = "Windenergie"
            if energy == "pv" and language == "en":
                energy_name = "photovoltaic energy"
            if energy == "pv" and language == "de":
                energy_name = "Freiflächenphotovoltaik"

            translation_vars = {
                "samplesize": self.samplesize,
                "energy_name": energy_name,
                "region": self.region,
                "minval": self.minval,
                "maxval": self.maxval,
            }

            self.ax.set_title(
                self.translate(self.label_set, "title", **translation_vars),
                weight="bold",
                loc="center",
                size=self.fontsizes_map["title"],
                pad=30,
            )

        if LQ != None:
            label_title = "map_lq"
            if LQ == "LQ":
                translation_vars = {"region": self.region}
                self.ax.set_title(
                    self.translate(label_title, "title_generic", **translation_vars),
                    weight="bold",
                    loc="center",
                    size=self.fontsizes_map["title"],
                    pad=30,
                )
            else:
                LQ_Text = self.lq_names_dict[LQ]

                translation_vars = {"region": self.region, "LQ_Text": LQ_Text}

                title = textwrap.fill(
                    self.translate(label_title, "title_lq", **translation_vars),
                    width=50,
                )
                self.ax.set_title(
                    title,
                    weight="bold",
                    loc="center",
                    size=self.fontsizes_map["title"],
                    pad=30,
                )

        if LS != None:
            label_title = "map_lq"
            LS_Text = self.ls_names_dict[LS]

        self.ax.set_title(
            self.translate(self.label_set, "title", **translation_vars),
            weight="bold",
            size=self.fontsizes_map["title"],
            pad=30,
            loc="center",
        )

    def save_fig(self, energy: str, save: bool = False):
        save_fn = f"{self.outpaths['plots']}maps_all/{self.short}_{energy}_{self.language}.png"
        self.check_existing_directory(save_fn)
        if save:
            plt.savefig(save_fn, dpi=self.dpi)

    def plot(self, energy: str, language: str = "en", save: bool = False):
        self.handles = (
            []
        )  # Reset handles at the start of each plot (otherwise the legend handles pile up for consecutive plot calls)
        self.handles_aoi = []
        self.set_language(language)
        start_time = time.perf_counter()

        self.read_raster(energy)
        self.subplot()

        # plot raster as image
        self.plot_raster()

        # plot excluded areas and aoi shapefile
        self.plot_aoi()

        # plot county boundaries (Landkreisgrenzen) if necessary
        # self.plot_aoi_county()

        # plot the wind energy suitability zones for wind energy in Lausitz-Spreewald
        if energy == "wind" and self.short == "lauspree":
            self.plot_wind_zones()

        # plot the excluded areas (built up areas, water bodies, relief)
        self.plot_exc()

        # plot capital cities of counties
        self.plot_cities()

        # if energy == 'wind':
        #     self.plot_wea()

        # remove ticks and labels of map
        self.xy_labels_ticks()
        # add north arrow as image
        self.north_arrow()
        # add inset map with germany overview
        self.inset_map()
        # add colorbar
        self.colorbar()
        # add scalebar
        self.scalebar()
        # add crs annotation as text
        self.annotate_crs()
        # set title for plot
        self.set_title(energy)
        # add legend
        self.add_legend()

        # remove spines from map layout
        self.ax.spines[:].set_visible(False)

        plt.tight_layout()

        self.save_fig(energy, save)

        plt.show()

        end_time = time.perf_counter()
        print(f"plot completed in {end_time - start_time:0.2f} seconds")

    def plot_naked(self, energy: str, save: bool = False):
        self.read_raster(energy)
        self.subplot()

        # plot raster as image
        self.plot_raster()

        # plot excluded areas and aoi shapefile
        self.plot_aoi()

        # remove spines from map layout
        self.ax.spines[:].set_visible(False)

        # remove ticks and labels of map
        self.xy_labels_ticks()

        self.save_fig(save=save)

    def plot_energy_comparison(self, language: str = "en", save: bool = False):
        """Plots both wind and PV energy maps side by side using subplots."""
        self.set_language(language)
        start_time = time.perf_counter()

        fig, axes = plt.subplots(1, 2, figsize=(20, 10), constrained_layout=True)

        titles_letter = iter(string.ascii_uppercase)

        for ax, energy in zip(axes, ["wind", "pv"]):
            self.handles = []  # Reset handles at the start of each plot
            self.ax = ax  # Assign the current axis to self.ax for compatibility with existing methods
            self.fig = fig

            if energy == "wind" and language == "en":
                energy_name = "Wind"
            if energy == "wind" and language == "de":
                energy_name = "Windenergie"
            if energy == "pv" and language == "en":
                energy_name = "PV"
            if energy == "pv" and language == "de":
                energy_name = "Freiflächenphotovoltaik"

            self.read_raster(energy)

            # Plot raster as an image
            self.plot_raster()
            self.plot_aoi()
            self.plot_exc()
            self.plot_cities()

            # Additional plots or overlays specific to wind energy
            if energy == "wind" and self.short == "lauspree":
                self.plot_wind_zones()

            # Remove ticks and labels of map
            self.xy_labels_ticks()
            # Add title for each subplot
            self.ax.set_title(
                rf"$\mathbf{{{next(titles_letter)}\ }}$"
                + f"{self.region} - {energy_name}",
                loc="left",
                size=self.fontsizes_map["title"],
                pad=25,
            )

            self.north_arrow()
            self.inset_map()
            self.colorbar()
            self.scalebar()
            self.annotate_crs()
            self.add_legend()
            self.ax.spines[:].set_visible(False)

            if language == "en":
                figure = "Figure"
            if language == "de":
                figure = "Abbildung"

            number_ingo = "1"
            number_lauspree = "2"

            if self.short == "ingo":
                self.fig.suptitle(
                    f"{figure} {number_ingo}",
                    x=0.05,
                    y=1.069,
                    ha="left",
                    fontsize=self.fontsizes_map["suptitle"],
                    weight="bold",
                )
            if self.short == "lauspree":
                self.fig.suptitle(
                    f"{figure} {number_lauspree}",
                    x=0.00,
                    y=1.069,
                    ha="left",
                    fontsize=self.fontsizes_map["suptitle"],
                    weight="bold",
                )

        # plt.tight_layout()

        if save:
            save_fn = f"{self.outpaths['plots']}/maps_all/comparison_{self.short}_{self.language}.png"
            self.check_existing_directory(save_fn)
            plt.savefig(save_fn, dpi=self.dpi, bbox_inches="tight")

        plt.show()

        end_time = time.perf_counter()
        print(f"Comparison plot completed in {end_time - start_time:0.2f} seconds")


filepaths_lauspree = {
    "lq_table": "X:/SmartArea/Tabellen/LQ_lauspree.xlsx",
    "shapes": "X:/SmartArea/Shapes/lauspree/*.shp",
    "csv": "X:/SmartArea/Tabellen/lauspree_complete.csv",
    "aoi": "X:/SmartArea/python/gis_source/lauspree/aoi.shp",
    "aoi_county": "X:/SmartArea/python/gis_source/lauspree/aoi_county.shp",
    "exc": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_lq/EXC.shp",
    "wind_zones": "X:/SmartArea/python/gis_source/lauspree/wind_suitability_zone.shp",
    "wea": "X:/SmartArea/python/gis_source/lauspree/wea.shp",
    "cities": "X:/SmartArea/python/gis_source/lauspree/cities.shp",
    "raster_wind": "X:/SmartArea/python/gis_export/lauspree/survey/raster/raster_final/lauspree_landscapes_wind_mean.tif",
    "raster_pv": "X:/SmartArea/python/gis_export/lauspree/survey/raster/raster_final/lauspree_landscapes_pv_mean.tif",
}
outpaths_lauspree = {
    "lq": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_lq/",
    "ls": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_ls/",
    "full": "X:/SmartArea/python/gis_export/lauspree/lq/",
    "excel": "X:/SmartArea/python/data_export/excel/",
    "shape": "X:/SmartArea/python/gis_export/lauspree/survey/shapes/",
    "raster": "X:/SmartArea/python/gis_export/lauspree/survey/raster/",
    "plots": "X:/SmartArea/python/plots/lauspree/",
}
lauspree = Maps(
    filepaths=filepaths_lauspree,
    region="Lausitz-Spreewald",
    short="lauspree",
    crs="epsg:25833",
    crs_name="ETRS 1989 UTM Zone 33N",
    outpaths=outpaths_lauspree,
)

filepaths_ingo = {
    "lq_table": "X:/SmartArea/Tabellen/LQ_ingo.xlsx",
    "shapes": "X:/SmartArea/Shapes/ingo/*.shp",
    "csv": "X:/SmartArea/Tabellen/ingo_complete.csv",
    "aoi": "X:/SmartArea/python/gis_source/ingo/aoi.shp",
    "aoi_county": "X:/SmartArea/python/gis_source/ingo/aoi_county.shp",
    "exc": "X:/SmartArea/python/gis_export/ingo/lq/shapes_lq/EXC.shp",
    "wind_zones": "",  # no designated wind areas in Ingolstadt
    "wea": "X:/SmartArea/python/gis_source/ingo/wea.shp",
    "cities": "X:/SmartArea/python/gis_source/ingo/cities.shp",
    "raster_wind": "X:/SmartArea/python/gis_export/ingo/survey/raster/raster_final/ingo_landscapes_wind_mean.tif",
    "raster_pv": "X:/SmartArea/python/gis_export/ingo/survey/raster/raster_final/ingo_landscapes_pv_mean.tif",
}
outpaths_ingo = {
    "lq": "X:/SmartArea/python/gis_export/ingo/lq/shapes_lq/",
    "ls": "X:/SmartArea/python/gis_export/ingo/lq/shapes_ls/",
    "full": "X:/SmartArea/python/gis_export/ingo/lq/",
    "excel": "X:/SmartArea/python/data_export/excel/",
    "shape": "X:/SmartArea/python/gis_export/ingo/survey/shapes/",
    "raster": "X:/SmartArea/python/gis_export/ingo/survey/raster/",
    "plots": "X:/SmartArea/python/plots/ingo/",
}
ingo = Maps(
    filepaths=filepaths_ingo,
    region="Ingolstadt",
    short="ingo",
    crs="epsg:25832",
    crs_name="ETRS 1989 UTM Zone 32N",
    outpaths=outpaths_ingo,
)

# lauspree.plot("pv")
# lauspree.plot("wind")
# lauspree.plot("pv")
# ingo.plot("wind")
# ingo.plot("pv")
# ingo.plot_energy_comparison(save=True, language="de")
# lauspree.plot_energy_comparison(save=True, language="de")
