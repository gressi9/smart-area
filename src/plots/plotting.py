# plotting.py

import string
import time
import numpy as np
import matplotlib as mpl
import geopandas as gpd
from matplotlib import pyplot as plt
import rasterio as rio
import seaborn as sns
from rasterio.plot import plotting_extent
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.colors import ListedColormap, BoundaryNorm
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
import matplotlib.patheffects as path_effects
import matplotlib.lines as mlines
import matplotlib.image as img
from matplotlib_scalebar.scalebar import ScaleBar
from matplotlib.patches import Patch
from matplotlib import rcParams

from typing import Any, Literal, TYPE_CHECKING, Optional, Tuple

if TYPE_CHECKING:
    from src.main import Main

# import custom utility functions
from core.utils import check_existing_directory, validate_inputs

from plots.plotting_constants import colormap_agreement

from core.translations import translate

sns.set_style("whitegrid", {"axes.grid": True})

# import custom data and variables
from plots.plotting_constants import (
    dpi,
    cmap_raster,
    cmap_shape,
    category_colors,
    fp_north_arrow,
    fp_shape_ger,
    fontsizes_map,
    valid_levels,
    valid_restrictions_plotting,
)

from core.translations import translations, translations_columns


class Plotting:
    def __init__(self, main: "Main"):
        self.main = main

    def read_raster(
        self,
        energy: str,
        landscape: Optional[str] = None,
        category: Optional[str] = None,
        field: Optional[str] = None,
        id_nr: Optional[str] = None,
        cluster: Optional[str] = None,
        agreement: Optional[str] = None,
        match: bool = False,
        comparison: bool = False,
    ) -> Any:
        validations = [
            (energy, self.main.energy, "energy"),
            (landscape, self.main.ls.valid_ls_survey, "landscape"),
            (category, self.main.data.valid_categories, "category"),
            (field, self.main.data.valid_fields, "field"),
            (id_nr, self.main.data.valid_ids, "id_number"),
            (cluster, self.main.cluster.valid_clusters, "cluster"),
            (agreement, valid_restrictions_plotting, "agreement"),
        ]
        for val, opts, name in validations:
            validate_inputs(val, opts, name)

        # Ensure only one of category, field, id_number, or cluster is not None
        provided_args = [
            category,
            field,
            id_nr,
            cluster,
            agreement,
            match,
            comparison,
        ]
        if sum(arg is not None and arg is not False for arg in provided_args) > 1:
            raise ValueError(
                "At most one of landscape, category, field, id_number, cluster, or agreement must be provided."
            )

        if landscape is not None:
            raster_path = f"{self.main.outpaths["raster"]}raster_landscape/{self.main.short}_{energy}_{landscape}_mean.tif"
        elif category is not None:
            raster_path = f"{self.main.outpaths["raster"]}raster_subset/columns/category/{self.main.short}_subset_columns_{category}_{energy}_mean.tif"
        elif field is not None:
            raster_path = f"{self.main.outpaths["raster"]}raster_subset/columns/field/{self.main.short}_subset_columns_{field}_{energy}_mean.tif"
        elif id_nr is not None:
            raster_path = f"{self.main.outpaths["raster"]}raster_id/{self.main.short}_ID{id_nr}_{energy}_mean.tif"
        elif cluster is not None:
            raster_path = f"{self.main.outpaths["raster"]}raster_cluster/{self.main.short}_cluster{cluster}_{energy}_mean.tif"
        elif agreement is not None:
            raster_path = f"{self.main.outpaths['restriction']}raster/raster_endprodukt/{self.main.short}_{energy}_{agreement}_agreement.tif"
        elif match:
            raster_path = f"{self.main.outpaths['restriction']}raster/raster_endprodukt/{self.main.short}_{energy}_match_categorical.tif"
        elif comparison:
            raster_path = f"{self.main.outpaths['restriction']}raster/raster_endprodukt/{self.main.short}_{energy}_comparison_categorical.tif"
        else:
            raster_path = f"{self.main.outpaths['raster']}raster_final/{self.main.short}_landscapes_{energy}_mean.tif"

        with rio.open(raster_path) as src:
            self.raster = src.read(1)
            self.bounds = plotting_extent(src)
            self.maxval = np.nanmax(self.raster).astype(float)
            self.minval = np.nanmin(self.raster).astype(float)
            self.nodata = src.nodata

        return self.raster, self.bounds, self.maxval, self.minval, self.nodata

    def define_custom_colormap(
        self,
        energy: str,
    ):
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        # Define the fixed color mapping
        with rio.open(
            f"{self.main.outpaths['restriction']}raster/raster_endprodukt/{self.main.short}_{energy}_comparison_categorical.tif"
        ) as src:
            encoded_raster = src.read(1)

        unique_values = np.unique(encoded_raster)
        unique_values = unique_values[
            unique_values != src.nodata
        ]  # remove nodata from list

        # Ensure values are sorted and mapped correctly
        sorted_values = sorted(unique_values)
        color_list = [category_colors[val] for val in sorted_values]
        custom_cmap = ListedColormap(color_list)
        # Add one more boundary than the number of unique values
        boundaries = np.append(sorted_values, sorted_values[-1] + 1)
        norm = BoundaryNorm(boundaries, custom_cmap.N, clip=True)
        ticks = sorted_values

        return custom_cmap, norm, ticks

    def plot_raster(
        self,
        energy: str,
        agreement: Optional[str] = None,
        match: bool = False,
        comparison: bool = False,
    ) -> None:
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        validate_inputs(
            agreement,
            valid_restrictions_plotting,
            "agreement",
        )
        if agreement == "merged":
            cmap, norm = colormap_agreement(agreement)
        elif agreement == "exc":
            cmap, norm = colormap_agreement(agreement)
        elif agreement == "res":
            cmap, norm = colormap_agreement(agreement)
        elif agreement == "free":
            cmap, norm = colormap_agreement(agreement)
        elif match:
            cmap = ListedColormap(
                ["none", "red", "green"]
            )  # 0=Transparent, 1=Red, 2=Green
            norm = mpl.colors.Normalize(vmin=0, vmax=2)  # type: ignore
        elif comparison:
            cmap, norm, ticks = self.define_custom_colormap(energy=energy)
        else:
            cmap = cmap_raster
            norm = mpl.colors.Normalize(vmin=0, vmax=100)  # type: ignore

        # Mask nodata values
        masked_data = np.ma.masked_equal(self.raster, self.nodata)

        # plot the raster file as an image
        self.ax.imshow(
            masked_data,
            extent=self.bounds,  # use the bounds as extent for image plot
            cmap=cmap,  # apply colormap to raster
            norm=norm,  # apply norm to raster
        )

    def colorbar(
        self,
        energy: str,
        language: str,
        agreement: Optional[str] = None,
        match: bool = False,
        comparison: bool = False,
        ticks_high_low: bool = False,
    ) -> None:
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        validate_inputs(
            agreement,
            valid_restrictions_plotting,
            "agreement",
        )
        validate_inputs(
            language,
            list(translations.keys()),
            "language",
        )

        if agreement == "merged":
            cmap, norm = colormap_agreement(agreement)
            ticks = [150, 250, 350]
            tick_labels = translations[language]["map_agreement_merged"]["tick_labels"]
            label = translations[language]["map_general"]["colorbar_agreement"]
        elif agreement == "exc":
            cmap, norm = colormap_agreement(agreement)
            ticks = [0, 50, 100]
            tick_labels = translations[language]["map_agreement_exc"]["tick_labels"]
            label = translations[language]["map_general"]["colorbar_agreement"]
        elif agreement == "res":
            cmap, norm = colormap_agreement(agreement)
            ticks = [0, 50, 100]
            tick_labels = translations[language]["map_agreement_res"]["tick_labels"]
            label = translations[language]["map_general"]["colorbar_agreement"]
        elif agreement == "free":
            cmap, norm = colormap_agreement(agreement)
            ticks = [0, 50, 100]
            tick_labels = translations[language]["map_agreement_free"]["tick_labels"]
            label = translations[language]["map_general"]["colorbar_agreement"]
        elif match:
            cmap = ListedColormap(["red", "green"])  # 0=Transparent, 1=Red, 2=Green
            norm = mpl.colors.Normalize(vmin=1, vmax=2)  # type: ignore
            ticks = [1.25, 1.75]
            tick_labels = translations[language]["map_match"]["tick_labels"]
            label = ""
        elif comparison:
            cmap, norm, ticks = self.define_custom_colormap(energy=energy)
            tick_labels = ticks
            ticks = np.array(ticks)
            midpoints = (ticks[:-1] + ticks[1:]) / 2
            midpoints = np.append(midpoints, ticks[-1] + 0.5)
            ticks = midpoints
            label = translations[language]["map_comparison"]["colorbar_label"]
        elif ticks_high_low:
            cmap = cmap_raster
            vmin = 0
            vmax = 100
            ticks = [0, 100]
            tick_labels = translations[language]["map_general"][
                "colorbar_ticks_high_low"
            ]
            norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)  # type: ignore
            label = translations[language]["map_general"]["colorbar"]
        else:
            cmap = cmap_raster
            vmin = 0
            vmax = 100
            ticks = [0, 20, 40, 60, 80, 100]
            tick_labels = [str(x) for x in ticks]
            norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)  # type: ignore
            label = translations[language]["map_general"]["colorbar"]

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
            mpl.cm.ScalarMappable(norm=norm, cmap=cmap),  # type: ignore
            cax=cbax,
            orientation="horizontal",
            label=label,
        )

        # Manually set the tick positions
        self.cbar.set_ticks(ticks)  # type: ignore
        self.cbar.set_ticklabels(tick_labels)

        # Add minor ticks at segment boundaries (example: 100, 200, 300, 400)
        if agreement == "merged":
            segment_ends = [100, 200, 300, 400]
            self.cbar.ax.tick_params(which="minor", length=5, width=1.5, color="black")
            self.cbar.set_ticks(segment_ends, minor=True)

        cbax.tick_params(
            which="major",
            labelsize=fontsizes_map["colorbar_ticks"],
            length=7,
            width=1,
        )
        cbax.tick_params(
            which="minor",
            labelsize=fontsizes_map["colorbar_ticks"],
            length=4,
            width=1,
        )

        self.cbar.set_label(
            label, fontsize=fontsizes_map["colorbar_label"], labelpad=pad  # type: ignore
        )

        # Set the linewidth and color of the colorbar frame
        for spine in cbax.spines.values():
            spine.set_linewidth(1)  # Set the desired linewidth here
            spine.set_edgecolor("black")  # Set the desired edge color here

    def read_shape(
        self,
        energy: str,
        restriction: Optional[str],
        level: Optional[str],
    ) -> gpd.GeoDataFrame:
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        validate_inputs(
            restriction,
            valid_restrictions_plotting,
            "restriction",
        )
        validate_inputs(
            level,
            valid_levels,
            "level",
        )

        self.shp = gpd.read_file(
            f"{self.main.outpaths['restriction']}shapes/{self.main.short}_{energy}_{restriction}_{level}.shp"
        )
        return self.shp

    def plot_shape(
        self,
        restriction: Optional[str],
        language: str,
    ) -> None:
        validate_inputs(
            restriction,
            valid_restrictions_plotting,
            "restriction",
        )
        validate_inputs(
            language,
            list(translations.keys()),
            "language",
        )
        if restriction == "free":
            color = "#09B054"
            handle = mpl.patches.Patch(  # type: ignore
                color=color,
                lw=0,
                label=translations[language]["legend_restriction_single"][restriction],
            )
            self.handles.append(handle)
        elif restriction == "res":
            color = "#FDC000"
            handle = mpl.patches.Patch(  # type: ignore
                color=color,
                lw=0,
                label=translations[language]["legend_restriction_single"][restriction],
            )
            self.handles.append(handle)
        elif restriction == "exc":
            color = "#C00505"
            handle = mpl.patches.Patch(  # type: ignore
                color=color,
                lw=0,
                label=translations[language]["legend_restriction_single"][restriction],
            )
            self.handles.append(handle)
        else:
            color = self.shp["status"].map(cmap_shape)
            for keys, colors in cmap_shape.items():
                handle = mpl.patches.Patch(  # type: ignore
                    color=colors,
                    lw=0,
                    label=translations[language]["legend_restriction"][keys],
                )
                self.handles.append(handle)

        self.shp.plot(
            ax=self.ax,
            lw=0,
            color=color,
        )

    def subplot(self) -> Tuple[Figure, Axes]:
        self.fig, self.ax = plt.subplots(figsize=(10, 10))
        return self.fig, self.ax

    def plot_aoi(
        self,
        language: str,
    ) -> None:
        validate_inputs(
            language,
            list(translations.keys()),
            "language",
        )
        aoi = gpd.read_file(self.main.filepaths["aoi"])
        color = "black"
        lw = 1.5
        aoi.plot(color="none", lw=lw, edgecolor=color, ax=self.ax, zorder=5)
        translation_vars = {"region": self.main.region}
        handle = mpl.patches.Patch(  # type: ignore
            color=color,
            lw=lw,
            fill=False,
            label=translate(
                translations,
                language,
                "map_general",
                "region",
                **translation_vars,
            ),
        )
        self.handles.append(handle)

    def plot_aoi_county(
        self,
        language: str,
    ) -> None:
        validate_inputs(
            language,
            list(translations.keys()),
            "language",
        )
        aoi = gpd.read_file(self.main.filepaths["aoi_county"])
        color = "black"
        lw = 1.5
        aoi.plot(color="none", lw=lw, edgecolor=color, ax=self.ax, zorder=5)
        handle = mpl.patches.Patch(  # type: ignore
            color=color,
            lw=lw,
            fill=False,
            label=translations[language]["map_general"]["county"],
        )
        self.handles.append(handle)

    def plot_texc(
        self,
        language: str,
    ) -> None:
        validate_inputs(
            language,
            list(translations.keys()),
            "language",
        )
        texc = gpd.read_file(f"{self.main.outpaths['lq']}EXC.shp")
        texc = texc.to_crs(self.main.crs)
        color = "grey"
        lw = 0
        alpha = 1
        texc.plot(color=color, lw=lw, alpha=alpha, ax=self.ax, zorder=4)
        handle = mpl.patches.Patch(  # type: ignore
            color=color,
            lw=lw,
            fill=True,
            alpha=alpha,
            label=translations[language]["map_general"]["texc"],
        )
        self.handles.append(handle)

    def plot_wind_zones(
        self,
        language: str,
    ) -> None:
        validate_inputs(
            language,
            list(translations.keys()),
            "language",
        )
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
        handle = mpl.patches.Patch(  # type: ignore
            color=color,
            hatch=hatch,
            lw=lw,
            fill=False,
            alpha=alpha,
            label=translations[language]["map_general"]["wind zones"],
        )
        self.handles.append(handle)

    def plot_wea(
        self,
        language: str,
    ) -> None:
        validate_inputs(
            language,
            list(translations.keys()),
            "language",
        )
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
            label=translations[language]["map_general"]["wea"],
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
                fontsize=fontsizes_map["city_labels"],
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
        north_arrow_image = img.imread(fp_north_arrow)

        # create an inset axis based on the existing axis for placing the north arrow inside the plot
        if self.main.short == "lauspree":
            ax_north = inset_axes(
                self.ax,
                width="5%",
                height="5%",
                loc="lower right",
                bbox_to_anchor=(-0.055, 0.06, 1, 1),
                bbox_transform=self.ax.transAxes,
            )
        if self.main.short == "ingo":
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

        ger_shp = gpd.read_file(fp_shape_ger)
        ger_shp.plot(color="none", linewidth=0.5, edgecolor="k", ax=inset_map)

        aoi_shp = gpd.read_file(self.main.filepaths["aoi"])
        aoi_shp = aoi_shp.to_crs(ger_shp.crs)  # type: ignore
        aoi_shp.plot(facecolor="red", linewidth=0, ax=inset_map)

        inset_map.set_xticks([])
        inset_map.set_yticks([])

        # Set the linewidth and color of the inset frame
        for spine in inset_map.spines.values():
            spine.set_linewidth(1)  # Set the desired linewidth here
            spine.set_edgecolor("black")  # Set the desired color here

    def scalebar(self) -> None:
        # Create a FontProperties object with the desired fontsize
        font_properties = {"size": fontsizes_map["scalebar"]}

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
            fontsize=fontsizes_map["crs_annotate"],
            transform=self.ax.transAxes,
        )

    def add_legend(self) -> None:
        # Add the legend to the plot for the shapefiles, handles created above in function
        if self.main.short == "lauspree":
            self.ax.legend(
                handles=self.handles,
                loc="upper right",
                frameon=False,
                fontsize=fontsizes_map["legend"],
            )
        if self.main.short == "ingo":
            self.ax.legend(
                handles=self.handles,
                loc="lower left",
                frameon=False,
                fontsize=fontsizes_map["legend"],
            )

    def annotate_categories(
        self,
        language: str,
    ) -> None:
        validate_inputs(
            language,
            list(translations.keys()),
            "language",
        )
        self.fig.text(
            s=translations[language]["annotation_categories"]["text"],  # type: ignore
            transform=plt.gca().transAxes,
            x=0.715,
            y=0.75,
            fontsize=12,
            ha="left",
            va="bottom",
            bbox=dict(facecolor="white", alpha=0.7, edgecolor="black"),
            in_layout=True,
        )

    def add_category_coding_legend(self) -> None:
        """
        Adds a text-based legend explaining the meaning of two-digit category codes.
        """
        # Invisible dummy for spacing, if needed
        dummy_patch = Patch(facecolor="white", edgecolor="white")

        explanation_lines = [
            "Two-digit category code:",
            "  1 = Exclusion area",
            "  2 = Restricted area",
            "  3 = Free of restrictions",
            "First digit: planning law",
            "Second digit: stakeholder perspective",
        ]

        # Create fake legend handles with text as labels
        handles = [dummy_patch for _ in explanation_lines]
        labels = explanation_lines

        self.ax.legend(
            handles=handles,
            labels=labels,
            loc="lower left",
            title="Category Coding",
            frameon=True,
            framealpha=0.9,
            fontsize=10,
            title_fontsize=11,
            handlelength=0,
            handletextpad=0,
            borderpad=1,
        )

    def set_title(
        self,
        input_data: Literal["raster", "shape"],
        energy: str,
        language: str,
        landscape: Optional[str] = None,
        category: Optional[str] = None,
        field: Optional[str] = None,
        id_nr: Optional[str] = None,
        cluster: Optional[str] = None,
        agreement: Optional[str] = None,
        match: bool = False,
        comparison: bool = False,
        restriction: Optional[str] = None,
        level: Optional[str] = None,
    ) -> None:
        validations = [
            (energy, self.main.energy, "energy"),
            (language, list(translations.keys()), "language"),
            (input_data, ["raster", "shape"], "input_data"),
            (landscape, self.main.ls.valid_ls_survey, "landscape"),
            (category, self.main.data.valid_categories, "category"),
            (field, self.main.data.valid_fields, "field"),
            (id_nr, self.main.data.valid_ids, "id_number"),
            (cluster, self.main.cluster.valid_clusters, "cluster"),
            (agreement, valid_restrictions_plotting, "agreement"),
            (restriction, valid_restrictions_plotting, "restriction"),
            (level, valid_levels, "level"),
        ]
        for val, opts, name in validations:
            validate_inputs(val, opts, name)

        energy_names = {
            ("wind", "en"): "wind energy",
            ("wind", "de"): "Windenergie",
            ("pv", "en"): "photovoltaic energy",
            ("pv", "de"): "Freiflächenphotovoltaik",
        }

        energy_name = energy_names[(energy, language)]

        if landscape is not None:
            label_set = "map_landscapes_survey"
            landscape_name = landscape
            translation_vars = {
                "landscape_name": landscape_name,
                "samplesize": self.main.data.samplesize,
            }
        elif category is not None:
            label_set = "map_category"
            n_category = self.main.data_analysis.get_count("category")[category]  # type: ignore
            category_name = translations_columns[language]["category"][category]
            translation_vars = {
                "category_name": (
                    category_name.lower() if language == "en" else category_name
                ),
                "n_category": n_category,
            }
        elif field is not None:
            label_set = "map_field"
            n_field = self.main.data.get_count("field")[field]  # type: ignore
            field_name = translations_columns[language]["field"][field]
            translation_vars = {
                "field_name": (field_name.lower() if language == "en" else field_name),
                "n_field": n_field,
            }
        elif id_nr is not None:
            label_set = "map_id"
            translation_vars = {"id_nr": str(id_nr)}
        elif cluster is not None:
            label_set = "map_cluster"
            cluster_id_dict = self.main.cluster.get_cluster_ids()
            n_cluster = len(cluster_id_dict[str(cluster)])
            cluster_name = str(int(cluster) + 1)
            translation_vars = {
                "cluster_name": cluster_name,
                "n_cluster": n_cluster,
            }
        elif agreement == "merged":
            label_set = "map_agreement_merged"
            translation_vars = {"samplesize": self.main.data.samplesize}
        elif agreement == "exc":
            label_set = "map_agreement_exc"
            translation_vars = {"samplesize": self.main.data.samplesize}
        elif agreement == "res":
            label_set = "map_agreement_res"
            translation_vars = {"samplesize": self.main.data.samplesize}
        elif agreement == "free":
            label_set = "map_agreement_free"
            translation_vars = {"samplesize": self.main.data.samplesize}
        elif match:
            label_set = "map_match"
            translation_vars = {"samplesize": self.main.data.samplesize}
        elif comparison:
            label_set = "map_comparison"
            translation_vars = {"samplesize": self.main.data.samplesize}
        elif restriction == "exc":
            label_set = "map_restriction_exc"
            translation_vars = {"level": level}
        elif restriction == "res":
            label_set = "map_restriction_res"
            translation_vars = {"level": level}
        elif restriction == "free":
            label_set = "map_restriction_free"
            translation_vars = {"level": level}
        elif restriction == "merged":
            label_set = "map_restriction_full"
            translation_vars = {}
        else:
            label_set = "map_all"
            translation_vars = {"samplesize": self.main.data.samplesize}

        if input_data == "raster":
            translation_vars.update(
                {
                    "energy_name": energy_name,
                    "region": self.main.region,
                    "minval": self.minval,
                    "maxval": self.maxval,
                }  # type: ignore
            )  # type: ignore
        elif input_data == "shape":
            translation_vars.update(
                {
                    "energy_name": energy_name,
                    "region": self.main.region,
                }  # type: ignore
            )  # type: ignore

        self.ax.set_title(
            translate(
                translations, language, label_set, "title", **translation_vars
            ),  # type: ignore
            fontweight="bold",
            size=fontsizes_map["title"],
            pad=25,
            loc="center",
        )

    def save_fig(
        self,
        energy: str,
        language: str,
        landscape: Optional[str] = None,
        category: Optional[str] = None,
        field: Optional[str] = None,
        id_nr: Optional[str] = None,
        cluster: Optional[str] = None,
        agreement: Optional[str] = None,
        match: bool = False,
        comparison: bool = False,
        restriction: Optional[str] = None,
        level: Optional[str] = None,
        save: bool = False,
    ) -> None:
        validations = [
            (energy, self.main.energy, "energy"),
            (language, list(translations.keys()), "language"),
            (landscape, self.main.ls.valid_ls_survey, "landscape"),
            (category, self.main.data.valid_categories, "category"),
            (field, self.main.data.valid_fields, "field"),
            (id_nr, self.main.data.valid_ids, "id_number"),
            (cluster, self.main.cluster.valid_clusters, "cluster"),
            (agreement, valid_restrictions_plotting, "agreement"),
            (restriction, valid_restrictions_plotting, "restriction"),
            (level, valid_levels, "level"),
        ]
        for val, opts, name in validations:
            validate_inputs(val, opts, name)

        if landscape is not None:
            save_fn = f"{self.main.outpaths['plots']}maps_landscape/{self.main.short}_{landscape}_{energy}_{language}.png"
        elif category is not None:
            save_fn = f"{self.main.outpaths['plots']}maps_category/{self.main.short}_{category}_{energy}_{language}.png"
        elif field is not None:
            save_fn = f"{self.main.outpaths['plots']}maps_field/{self.main.short}_{field}_{energy}_{language}.png"
        elif id_nr is not None:
            save_fn = f"{self.main.outpaths['plots']}maps_id/{self.main.short}_ID{str(id_nr)}_{energy}_{language}.png"
        elif cluster is not None:
            save_fn = f"{self.main.outpaths['plots']}maps_cluster/{self.main.short}_cluster{str(cluster)}_{energy}_{language}.png"
        elif agreement is not None:
            save_fn = f"{self.main.outpaths['plots']}comparison/{self.main.short}_agreement_{agreement}_{energy}_{language}.png"
        elif match:
            save_fn = f"{self.main.outpaths['plots']}comparison/{self.main.short}_match_{energy}_{language}.png"
        elif comparison:
            save_fn = f"{self.main.outpaths['plots']}comparison/{self.main.short}_comparison_{energy}_{language}.png"
        elif restriction is not None:
            save_fn = f"{self.main.outpaths['plots']}restrictions/{self.main.short}_{energy}_{restriction}_{level}_{language}.png"
        else:
            save_fn = f"{self.main.outpaths['plots']}maps_all/{self.main.short}_{energy}_{language}.png"

        if save:
            check_existing_directory(save_fn)
            plt.savefig(save_fn, dpi=dpi, bbox_inches="tight")

    def plot(
        self,
        input_data: Literal["shape", "raster"],
        energy: str,
        landscape: Optional[str] = None,
        category: Optional[str] = None,
        field: Optional[str] = None,
        id_nr: Optional[str] = None,
        cluster: Optional[str] = None,
        agreement: Optional[str] = None,
        match: bool = False,
        comparison: bool = False,
        restriction: Optional[str] = None,
        level: Optional[str] = None,
        plot_county: bool = False,
        plot_texc: bool = True,
        plot_wea: bool = False,
        plot_wea_zones: bool = False,
        language: str = "en",
        ticks_high_low: bool = False,
        save: bool = False,
    ):
        """
        Plots spatial data for the specified input type and energy.

        Args:
            input_data (Literal["shape", "raster"]):
                Type of input data to plot.
                Allowed values: "shape" for vector data, "raster" for raster data.
            energy (Literal["wind", "pv"]):
                Energy type to plot.
                Allowed values: "wind", "pv".
            restriction (Literal["free", "exc", "res", "merged"], optional):
                Restriction type for the plot.
                Allowed values: "free", "exc", "res", "merged". Default is "free".
            level (Literal["base", "dissolved", "overlay", "full"], optional):
                Level of shape processing.
                Allowed values: "base", "dissolved", "overlay", "full". Default is "overlay".
            language (str, optional):
                Language for plot labels. Default is "en".
            save (bool, optional):
                Whether to save the plot. Default is True.

        Returns:
            None
        """
        validations = [
            (energy, self.main.energy, "energy"),
            (language, list(translations.keys()), "language"),
            (input_data, ["raster", "shape"], "input_data"),
            (landscape, self.main.ls.valid_ls_survey, "landscape"),
            (category, self.main.data.valid_categories, "category"),
            (field, self.main.data.valid_fields, "field"),
            (id_nr, self.main.data.valid_ids, "id_number"),
            (cluster, self.main.cluster.valid_clusters, "cluster"),
            (agreement, valid_restrictions_plotting, "agreement"),
            (restriction, valid_restrictions_plotting, "restriction"),
            (level, valid_levels, "level"),
        ]
        for val, opts, name in validations:
            validate_inputs(val, opts, name)

        # Temporarily enable LaTeX rendering for this plot
        rcParams["text.usetex"] = True  # Turn on LaTeX rendering

        rcParams["font.family"] = (
            "sans-serif"  # Font family (e.g., 'serif', 'sans-serif')
        )
        rcParams["font.serif"] = ["DejaVu Sans"]  # Specific sans font

        self.handles = (
            []
        )  # Reset handles at the start of each plot (otherwise the legend handles pile up for consecutive plot calls)
        start_time = time.perf_counter()

        self.subplot()

        if input_data == "raster":
            self.read_raster(
                energy,
                landscape,
                category,
                field,
                id_nr,
                cluster,
                agreement,
                match,
                comparison,
            )
            self.plot_raster(energy, agreement, match, comparison)
        elif input_data == "shape":
            self.read_shape(energy, restriction, level)
            self.plot_shape(restriction, language)
        else:
            raise ValueError(f"Invalid value for input_data: {input_data}")

        if comparison:
            self.annotate_categories(language)
            self.add_category_coding_legend()

        # plot aoi shapefile
        self.plot_aoi(language)

        # plot county boundaries (Landkreisgrenzen) if necessary
        if plot_county:
            self.plot_aoi_county(language)

        # plot the wind energy suitability zones for wind energy in Lausitz-Spreewald
        if plot_wea_zones:
            if energy == "wind" and self.main.short == "lauspree":
                self.plot_wind_zones(language)

        # plot the excluded areas (built up areas, water bodies, relief)
        if plot_texc:
            self.plot_texc(language)

        # plot capital cities of counties
        self.plot_cities()

        if plot_wea:
            self.plot_wea(language)

        # remove ticks and labels of map
        self.xy_labels_ticks()
        # add north arrow as image
        self.north_arrow()
        # add inset map with germany overview
        self.inset_map()
        if input_data == "raster":
            # add colorbar
            self.colorbar(
                energy, language, agreement, match, comparison, ticks_high_low
            )
        # add scalebar
        self.scalebar()
        # add crs annotation as text
        self.annotate_crs()
        # if input_data == "raster":
        # set title for plot
        self.set_title(
            input_data,
            energy,
            language,
            landscape,
            category,
            field,
            id_nr,
            cluster,
            agreement,
            match,
            comparison,
            restriction,
            level,
        )

        # add legend
        self.add_legend()

        # remove spines from map layout
        self.ax.spines[:].set_visible(False)

        plt.tight_layout()

        self.save_fig(
            energy,
            language,
            landscape,
            category,
            field,
            id_nr,
            cluster,
            agreement,
            match,
            comparison,
            restriction,
            level,
            save,
        )

        plt.show()

        end_time = time.perf_counter()
        print(f"plot completed in {end_time - start_time:0.2f} seconds")

        # Turn off LaTeX rendering for the rest of the script
        rcParams["text.usetex"] = False  # Turn off LaTeX rendering

    def plot_energy_comparison(
        self,
        input_data: Literal["raster", "shape"],
        landscape: Optional[str] = None,
        category: Optional[str] = None,
        field: Optional[str] = None,
        id_nr: Optional[str] = None,
        cluster: Optional[str] = None,
        restriction: Optional[str] = None,
        level: Optional[str] = None,
        plot_county: bool = False,
        plot_texc: bool = True,
        plot_wea: bool = False,
        plot_wea_zones: bool = False,
        region_title: bool = True,
        language: str = "en",
        ticks_high_low: bool = False,
        save: bool = False,
    ) -> None:
        """Plots both wind and PV energy maps side by side using subplots."""
        validations = [
            (language, list(translations.keys()), "language"),
            (input_data, ["raster", "shape"], "input_data"),
            (landscape, self.main.ls.valid_ls_survey, "landscape"),
            (category, self.main.data.valid_categories, "category"),
            (field, self.main.data.valid_fields, "field"),
            (id_nr, self.main.data.valid_ids, "id_number"),
            (cluster, self.main.cluster.valid_clusters, "cluster"),
            (restriction, valid_restrictions_plotting, "restriction"),
            (level, valid_levels, "level"),
        ]
        for val, opts, name in validations:
            validate_inputs(val, opts, name)

        # Temporarily enable LaTeX rendering for this plot
        rcParams["text.usetex"] = True  # Turn on LaTeX rendering
        rcParams["font.family"] = "sans-serif"
        rcParams["font.serif"] = ["DejaVu Sans"]  # Specific sans font

        start_time = time.perf_counter()

        fig, axes = plt.subplots(1, 2, figsize=(20, 10), constrained_layout=True)
        titles_letter = iter(string.ascii_uppercase)

        for ax, energy in zip(axes, ["wind", "pv"]):
            self.handles = []  # Reset handles at the start of each plot
            self.ax = ax  # Assign the current axis to self.ax for compatibility with existing methods
            self.fig = fig

            energy_names = {
                ("wind", "en"): "Wind energy",
                ("wind", "de"): "Windenergie",
                ("pv", "en"): "Photovoltaic energy",
                ("pv", "de"): "Freiflächenphotovoltaik",
            }

            energy_name = energy_names[(energy, language)]

            if input_data == "raster":
                self.read_raster(energy, landscape, category, field, id_nr, cluster)
                self.plot_raster(energy=energy)
            if input_data == "shape":
                self.read_shape(energy, restriction, level)
                self.plot_shape(restriction, language)

            self.plot_aoi(language)
            if plot_county:
                self.plot_aoi_county(language)
            if plot_texc:
                self.plot_texc(language)
            if plot_wea:
                self.plot_wea(language)
            self.plot_cities()

            # Additional plots or overlays specific to wind energy
            if energy == "wind" and self.main.short == "lauspree":
                if plot_wea_zones:
                    self.plot_wind_zones(language)

            # Remove ticks and labels of map
            self.xy_labels_ticks()
            # Add title for each subplot

            title_prefix = (
                f"{self.main.region} - {energy_name}"
                if region_title
                else f"{energy_name}"
            )
            if landscape is not None:
                title = (
                    rf"$\mathbf{{{next(titles_letter)}\ }}$"
                    + f"{title_prefix}\n{translations[language]["map_general"]["landscape"]} {landscape}"
                )
                save_fn = f"{self.main.outpaths['plots']}/maps_landscape/comparison_{self.main.short}_{landscape}_{language}.png"
            elif category is not None:
                n_category = self.main.data_analysis.get_count("category")[category]  # type: ignore
                title = (
                    rf"$\mathbf{{{next(titles_letter)}\ }}$"
                    + f"{title_prefix}\n{translations[language]["map_general"]["category"]}: {translations_columns[language]["category"][category]} (n={n_category})"
                )
                save_fn = f"{self.main.outpaths['plots']}/maps_field/comparison_{self.main.short}_{category}_{language}.png"

            elif field is not None:
                n_field = self.main.data.get_count("field")[field]  # type: ignore
                title = (
                    rf"$\mathbf{{{next(titles_letter)}\ }}$"
                    + f"{title_prefix}\n{translations_columns[language]["field"][field]} (n={n_field})"
                )
                save_fn = f"{self.main.outpaths['plots']}/maps_field/comparison_{self.main.short}_{field}_{language}.png"

            elif id_nr is not None:
                title = (
                    rf"$\mathbf{{{next(titles_letter)}\ }}$"
                    + f"{title_prefix}\nID{str(id_nr)}"
                )
                save_fn = f"{self.main.outpaths['plots']}/maps_id/comparison_{self.main.short}_{str(id_nr)}_{language}.png"

            elif cluster is not None:
                cluster_id_dict = self.main.cluster.get_cluster_ids()
                n_cluster = len(cluster_id_dict[str(cluster)])
                title = (
                    rf"$\mathbf{{{next(titles_letter)}\ }}$"
                    + f"{title_prefix}\nCluster {str(int(cluster)+1)} (n={n_cluster})"
                )
                save_fn = f"{self.main.outpaths['plots']}/maps_cluster/comparison_{self.main.short}_{str(int(cluster)+1)}_{language}.png"

            else:
                title_text = (
                    f"{title_prefix} (N = {self.main.data.samplesize})"
                    if input_data == "raster"
                    else f"{title_prefix}"
                )
                title = rf"$\mathbf{{{next(titles_letter)}\ }}$" + title_text
                save_fn = f"{self.main.outpaths['plots']}/maps_all/comparison_{self.main.short}_{input_data}_{language}.png"

            self.ax.set_title(
                title,
                loc="left",
                size=fontsizes_map["title"],
                pad=25,
            )

            self.north_arrow()
            self.inset_map()
            if input_data == "raster":
                self.colorbar(
                    energy,
                    language,
                    # agreement,
                    # match,
                    # comparison,
                    ticks_high_low=ticks_high_low,
                )
            self.scalebar()
            self.annotate_crs()
            self.add_legend()
            self.ax.spines[:].set_visible(False)

            if self.main.short == "ingo":
                x = 0.05
                y = 1.06
            if self.main.short == "lauspree":
                x = 0
                y = 1.06

            if input_data == "raster":
                print(f"{energy}:\nminval = {self.minval}\nmaxval = {self.maxval}")

        if save:
            check_existing_directory(save_fn)
            plt.savefig(save_fn, dpi=dpi, bbox_inches="tight")

        plt.show()

        end_time = time.perf_counter()
        print(f"Comparison plot completed in {end_time - start_time:0.2f} seconds")

        # Turn off LaTeX rendering for the rest of the script
        rcParams["text.usetex"] = False  # Turn off LaTeX rendering
