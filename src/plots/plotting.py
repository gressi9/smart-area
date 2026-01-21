# plotting.py

import inspect
import string
import time
import warnings
import numpy as np
import matplotlib as mpl
import matplotlib.patches as mpatches
import geopandas as gpd
from matplotlib import pyplot as plt
import rasterio as rio
import seaborn as sns
from rasterio.plot import plotting_extent
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.colors import ListedColormap, BoundaryNorm, Normalize
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
import matplotlib.patheffects as path_effects
import matplotlib.lines as mlines
import matplotlib.image as img
from matplotlib_scalebar.scalebar import ScaleBar
from matplotlib.patches import Patch
from matplotlib import rcParams

from typing import Dict, Literal, TYPE_CHECKING, Optional, Sequence

if TYPE_CHECKING:
    from src.main import Main

# import custom utility functions
from config import PlotKind

from plots.plotting_constants import colormap_agreement

from core.translations import translate, translations, translations_columns

sns.set_style("whitegrid", {"axes.grid": True})

# import custom data and variables
from plots.plotting_constants import (
    dpi,
    cmap_raster,
    cmap_restrictions,
    category_colors,
    fp_north_arrow,
    fp_shape_ger,
    fontsizes_map,
    wind_zone_color,
)


class Plotting:
    def __init__(self, main: "Main"):
        self.main = main

    def _resolve_plot_spec(self, kind: PlotKind, **kwargs) -> Dict:
        mode = kwargs.get("mode")
        spec = {
            "raster_path": None,
            "shape_path": None,
            "cmap": None,
            "norm": None,
            "ticks": None,
            "tick_labels": None,
            "minor_ticks": None,
            "label_cmap": "",
            "label_set": "",
            "title_key": f"title_{mode}",
            "translation_vars": {},
            "shape_color": None,
            "legend_items": None,
            "legend_mode": None,  # "single" | "merged"
        }

        energy = kwargs.get("energy")
        assert isinstance(energy, str), "energy must be provided as a string"
        language = kwargs.get("language", "en")

        restriction = kwargs.get("restriction")
        level = kwargs.get("level")
        agreement = kwargs.get("agreement")
        scenario = kwargs.get("scenario")

        landscape = kwargs.get("landscape")
        category = kwargs.get("category")
        field = kwargs.get("field")
        id_nr = kwargs.get("id_nr")
        cluster = kwargs.get("cluster")

        if kind in [
            "landscape",
            "category",
            "field",
            "id_nr",
            "cluster",
            "mean",
        ]:
            # --- base raster defaults ---
            spec["raster_path"] = self.main.paths._select_raster_path(
                energy,
                landscape=kwargs.get("landscape"),
                category=kwargs.get("category"),
                field=kwargs.get("field"),
                id_nr=kwargs.get("id_nr"),
                cluster=kwargs.get("cluster"),
            )
            spec["cmap"] = cmap_raster
            spec["norm"] = Normalize(vmin=0, vmax=100)
            spec["ticks"] = [0, 20, 40, 60, 80, 100]
            spec["tick_labels"] = [str(x) for x in spec["ticks"]]
            spec["label_cmap"] = translations[language]["map_general"]["colorbar"]
            spec["label_set"] = f"map_{kind}"

            if kind == "landscape":
                if landscape is None:
                    raise ValueError(
                        "landscape parameter is required when kind='landscape'"
                    )
                landscape_name = landscape
                spec["translation_vars"] = {
                    "landscape_name": landscape_name,
                    "samplesize": self.main.data.samplesize,
                }

            elif kind == "category":
                if category is None:
                    raise ValueError(
                        "category parameter is required when kind='category'"
                    )
                n_category = self.main.data_analysis.get_count(f"{kind}")[category]  # type: ignore
                category_name = translations_columns[language][f"{kind}"][category]
                spec["translation_vars"] = {
                    "category_name": (
                        category_name.lower() if language == "en" else category_name
                    ),
                    "n_category": n_category,
                }

            elif kind == "field":
                if field is None:
                    raise ValueError("field parameter is required when kind='field'")
                n_field = self.main.data.get_count(f"{kind}")[field]  # type: ignore
                field_name = translations_columns[language][f"{kind}"][field]
                spec["translation_vars"] = {
                    "field_name": (
                        field_name.lower() if language == "en" else field_name
                    ),
                    "n_field": n_field,
                }

            elif kind == "id_nr":
                spec["translation_vars"] = {"id_nr": str(id_nr)}

            elif kind == "cluster":
                if cluster is None:
                    raise ValueError(
                        "cluster parameter is required when kind='cluster'"
                    )
                cluster_id_dict = self.main.cluster.get_cluster_ids()
                n_cluster = len(cluster_id_dict[str(cluster)])
                cluster_name = str(int(cluster) + 1)
                spec["translation_vars"] = {
                    "cluster_name": cluster_name,
                    "n_cluster": n_cluster,
                }

            elif kind == "mean":
                spec["translation_vars"] = {"samplesize": self.main.data.samplesize}

        elif kind == "restriction":
            if restriction is None:
                raise ValueError(
                    "restriction parameter is required when kind='restriction'"
                )
            if level is None:
                raise ValueError("level parameter is required when kind='restriction'")
            spec["shape_path"] = self.main.paths.restrictions_out(
                energy=energy,
                restriction=restriction,
                level=level,
                scenario=scenario,
            )
            spec["label_set"] = f"map_restriction_{restriction}"
            spec["translation_vars"] = {"level": level}

            if restriction in ["exc", "res", "free"]:
                spec["legend_mode"] = "single"
                spec["shape_color"] = cmap_restrictions[restriction]
                spec["legend_items"] = [
                    {
                        "color": cmap_restrictions[restriction],
                        "label": translations[language]["legend_restriction_single"][
                            restriction
                        ],
                    }
                ]

            else:
                spec["legend_mode"] = "merged"
                spec["shape_color"] = "by_status"
                spec["legend_items"] = [
                    {
                        "color": color,
                        "label": translations[language]["legend_restriction"][keys],
                    }
                    for keys, color in cmap_restrictions.items()
                ]

        elif kind == "agreement":
            if agreement is None:
                raise ValueError(
                    "agreement parameter is required when kind='agreement'"
                )
            spec["raster_path"] = self.main.paths.agreement_out(
                energy=energy,
                restriction=agreement,
                scenario=scenario,
            )
            agreement_config = {
                "merged": {
                    "ticks": [150, 250, 350],
                    "minor_ticks": [100, 200, 300, 400],
                },
                "exc": {"ticks": [0, 50, 100]},
                "res": {"ticks": [0, 50, 100]},
                "free": {"ticks": [0, 50, 100]},
            }
            conf = agreement_config[agreement]
            spec["cmap"], spec["norm"] = colormap_agreement(agreement)
            spec["ticks"] = conf["ticks"]
            spec["tick_labels"] = translations[language][f"map_agreement_{agreement}"][
                "tick_labels"
            ]
            spec["minor_ticks"] = conf.get("minor_ticks", None)
            spec["label_set"] = f"map_agreement_{agreement}"
            spec["label_cmap"] = translations[language]["map_general"][
                f"colorbar_{kind}"
            ]
            spec["translation_vars"] = {"samplesize": self.main.data.samplesize}

        elif kind == "match":
            spec["raster_path"] = self.main.paths.comparison_match_out(
                energy=energy,
                scenario=scenario,
            )
            spec["cmap"] = ListedColormap(
                ["red", "green"]
            )  # 0=Transparent, 1=Red, 2=Green
            spec["norm"] = Normalize(vmin=1, vmax=2)
            spec["ticks"] = [1.25, 1.75]
            spec["tick_labels"] = translations[language][f"map_{kind}"]["tick_labels"]
            spec["label_set"] = f"map_{kind}"
            spec["label_cmap"] = ""
            spec["translation_vars"] = {"samplesize": self.main.data.samplesize}

        elif kind == "comparison":
            spec["raster_path"] = self.main.paths.comparison_out(
                energy=energy,
                scenario=scenario,
            )
            spec["cmap"], spec["norm"], ticks = self._define_custom_colormap(energy)
            spec["cmap"] = "Paired"
            spec["tick_labels"] = ticks
            ticks = np.array(ticks)
            midpoints = (ticks[:-1] + ticks[1:]) / 2
            midpoints = np.append(midpoints, ticks[-1] + 0.5)
            ticks = midpoints.tolist()
            spec["ticks"] = ticks
            spec["label_set"] = f"map_{kind}"
            spec["label_cmap"] = translations[language][f"map_{kind}"]["colorbar_label"]
            spec["translation_vars"] = {"samplesize": self.main.data.samplesize}

        # add base variables for every plot
        energy_name = translations[language]["energy_name"][energy]

        base_vars = {
            "energy_name": energy_name,
            "region": self.main.region,
        }

        spec["translation_vars"].update(base_vars)

        return spec

    def _read_raster(
        self,
        raster_path: str,
    ) -> None:
        with rio.open(raster_path) as src:
            self.raster = src.read(1)
            self.bounds = plotting_extent(src)
            self.maxval = np.nanmax(self.raster).astype(float)
            self.minval = np.nanmin(self.raster).astype(float)
            self.nodata = src.nodata

    def _define_custom_colormap(
        self,
        energy: str,
    ):
        # Define the fixed color mapping
        with rio.open(self.main.paths.comparison_out(energy, None)) as src:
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

    def _plot_raster(
        self,
        *,
        cmap,
        norm,
    ) -> None:
        # Mask nodata values
        masked_data = np.ma.masked_equal(self.raster, self.nodata)

        # plot the raster file as an image
        self.ax.imshow(
            masked_data,
            extent=self.bounds,  # use the bounds as extent for image plot
            cmap=cmap,  # apply colormap to raster
            norm=norm,  # apply norm to raster
        )

    def _colorbar(
        self,
        *,
        ticks: Sequence[float | int],
        tick_labels: str | Sequence[str],
        label: str | Sequence[str],
        cmap,
        norm,
        minor_ticks: Optional[Sequence[float | int]] = None,
    ) -> None:
        cmap = cmap
        norm = norm
        ticks = ticks
        tick_labels = tick_labels
        label = label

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
        self.cbar.set_ticks(ticks)
        self.cbar.set_ticklabels(tick_labels)

        if minor_ticks:
            self.cbar.ax.tick_params(which="minor", length=5, width=1.5, color="black")
            self.cbar.set_ticks(minor_ticks, minor=True)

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

    def _read_shape(
        self,
        shp_path: str,
    ) -> None:
        self.shp = gpd.read_file(shp_path)

    def _plot_shape(
        self,
        spec: dict,
    ) -> None:
        if spec["shape_color"] == "by_status":
            color = self.shp["status"].map(cmap_restrictions)
        else:
            color = spec["shape_color"]

        self.shp.plot(
            ax=self.ax,
            lw=0,
            color=color,
        )

        for item in spec["legend_items"]:
            handle = mpatches.Patch(
                color=item["color"],
                lw=0,
                label=item["label"],
            )
            self.handles.append(handle)

    def _subplot(self) -> tuple[Figure, Axes]:
        self.fig, self.ax = plt.subplots(figsize=(10, 10))
        return self.fig, self.ax

    def _plot_aoi(
        self,
        language: str,
    ) -> None:
        aoi = gpd.read_file(self.main.paths._aoi)
        color = "black"
        lw = 1.5
        aoi.plot(color="none", lw=lw, edgecolor=color, ax=self.ax, zorder=5)
        translation_vars = {"region": self.main.region}
        handle = mpatches.Patch(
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

    def _plot_aoi_county(
        self,
        language: str,
    ) -> None:
        aoi = gpd.read_file(self.main.paths._aoi_county)
        color = "black"
        lw = 1.5
        aoi.plot(color="none", lw=lw, edgecolor=color, ax=self.ax, zorder=5)
        handle = mpatches.Patch(
            color=color,
            lw=lw,
            fill=False,
            label=translations[language]["map_general"]["county"],
        )
        self.handles.append(handle)

    def _plot_texc(
        self,
        language: str,
    ) -> None:
        texc = gpd.read_file(self.main.paths._exc_path)
        texc = texc.to_crs(self.main.crs)
        color = "grey"
        lw = 0
        alpha = 1
        texc.plot(color=color, lw=lw, alpha=alpha, ax=self.ax, zorder=4)
        handle = mpatches.Patch(
            color=color,
            lw=lw,
            fill=True,
            alpha=alpha,
            label=translations[language]["map_general"]["texc"],
        )
        self.handles.append(handle)

    def _plot_wind_zones(
        self,
        language: str,
    ) -> None:
        if self.main.paths._windzones is None:
            warnings.warn(
                f"Wind suitability zones are not available for the region {self.main.region}."
            )
            return  # Skip if windzones not available for this region

        wind = gpd.read_file(self.main.paths._windzones)
        color = wind_zone_color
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
        handle = mpatches.Patch(
            color=color,
            hatch=hatch,
            lw=lw,
            fill=False,
            alpha=alpha,
            label=translations[language]["map_general"]["wind zones"],
        )
        self.handles.append(handle)

    def _plot_wea(
        self,
        language: str,
    ) -> None:
        wea = gpd.read_file(self.main.paths._wea)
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

    def _plot_cities(self) -> None:
        cities = gpd.read_file(self.main.paths.cities)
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

    def _xy_labels_ticks(self) -> None:
        # remove y labels and ticks
        self.ax.set_ylabel("")
        self.ax.set_yticks([])
        self.ax.set_yticklabels([])

        # remove x labels and ticks
        self.ax.set_xlabel("")
        self.ax.set_xticks([])
        self.ax.set_xticklabels([])

    def _north_arrow(self) -> None:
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

    def _inset_map(self) -> None:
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

        aoi_shp = gpd.read_file(self.main.paths._aoi)
        aoi_shp = aoi_shp.to_crs(ger_shp.crs)  # type: ignore
        aoi_shp.plot(facecolor="red", linewidth=0, ax=inset_map)

        inset_map.set_xticks([])
        inset_map.set_yticks([])

        # Set the linewidth and color of the inset frame
        for spine in inset_map.spines.values():
            spine.set_linewidth(1)  # Set the desired linewidth here
            spine.set_edgecolor("black")  # Set the desired color here

    def _scalebar(self) -> None:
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

    def _annotate_crs(self) -> None:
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

    def _add_legend(self) -> None:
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

    def _annotate_categories(
        self,
        language: str,
    ) -> None:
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

    def _add_category_coding_legend(self) -> None:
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

    def _set_title(
        self,
        *,
        spec: dict,
        language: str,
        loc: Literal["left", "center", "right"] | None = "center",
        letter_prefix: Optional[str] = None,
        text_prefix: Optional[str] = None,
    ) -> None:
        title = translate(
            translations,
            language,
            spec["label_set"],
            spec["title_key"],
            **spec["translation_vars"],
        )

        full_title = ""
        if letter_prefix:
            full_title += f"{letter_prefix} "
        if text_prefix:
            full_title += f"{text_prefix}\n"
        full_title += title  # type: ignore

        self.ax.set_title(
            full_title,  # type: ignore
            fontweight="bold",
            size=fontsizes_map["title"],
            pad=25,
            loc=loc,
        )

    def _save_fig(
        self,
        kind: PlotKind,
        mode: Literal["single", "double"],
        save: bool = False,
        **kwargs,
    ) -> None:
        if save:
            save_fn = self.main.paths._map_out(
                kind=kind,
                energy=kwargs.get("energy"),
                language=kwargs.get("language", "en"),
                double=(mode == "double"),
                # Pass all optional parameters
                landscape=kwargs.get("landscape"),
                category=kwargs.get("category"),
                field=kwargs.get("field"),
                id_nr=kwargs.get("id_nr"),
                cluster=kwargs.get("cluster"),
                restriction=kwargs.get("restriction"),
                level=kwargs.get("level"),
                agreement=kwargs.get("agreement"),
                scenario=kwargs.get("scenario"),
            )
            plt.savefig(save_fn, dpi=dpi, bbox_inches="tight")

    def plot(
        self,
        *,
        kind: PlotKind,
        mode: Literal["single", "double"],
        energy: Optional[str] = None,
        language: str = "en",
        # optional parameters for different kinds of plots
        landscape: Optional[str] = None,
        category: Optional[str] = None,
        field: Optional[str] = None,
        id_nr: Optional[str] = None,
        cluster: Optional[str] = None,
        restriction: Optional[str] = None,
        level: Optional[str] = None,
        agreement: Optional[str] = None,
        # design options
        plot_county: bool = False,
        plot_texc: bool = True,
        plot_wea: bool = False,
        plot_wea_zones: bool = False,
        simple_ticks: bool = False,
        region_title: bool = True,
        comparison_legend: bool = True,
        # scenario selection (optional)
        scenario: Optional[str] = None,
        # save option
        save: bool = False,
    ) -> None:
        start_time = time.perf_counter()
        # Temporarily enable LaTeX rendering for this plot
        rcParams["text.usetex"] = True  # Turn on LaTeX rendering
        rcParams["font.family"] = "sans-serif"
        rcParams["font.serif"] = ["DejaVu Sans"]

        # Validate mode
        if mode not in ["single", "double"]:
            raise ValueError(f"Unknown mode '{mode}'. Choose 'single' or 'double'.")

        # Validate energy parameter
        if mode == "single" and energy is None:
            raise ValueError("energy parameter is required for mode='single'")
        if mode == "double" and energy is not None:
            raise ValueError("For mode='double', do not specify energy parameter")

        if mode == "single":
            self.fig, self.ax = self._subplot()
            axes = [self.ax]  # unify handling of axes in loop
            energies = [energy]
            loc = "center"
        elif mode == "double":
            self.fig, axes = plt.subplots(
                1, 2, figsize=(20, 10), constrained_layout=True
            )
            energies = self.main.energy  # e.g. ['wind', 'pv']
            loc = "left"
        else:
            raise ValueError("Unknown mode. Choose 'single' or 'double'.")

        titles_letter = iter(string.ascii_uppercase)

        for ax, energy in zip(axes, energies):
            self.ax = ax  # Assign the current axis to self.ax for compatibility with existing methods
            self.handles = []  # Reset handles at the start of each subplot
            context = dict(
                energy=energy,
                mode=mode,
                language=language,
                landscape=landscape,
                category=category,
                field=field,
                id_nr=id_nr,
                cluster=cluster,
                restriction=restriction,
                level=level,
                agreement=agreement,
                scenario=scenario,
            )

            spec = self._resolve_plot_spec(kind, **context)
            # raster plotting
            if spec["raster_path"]:
                self._read_raster(raster_path=spec["raster_path"])
                # update translation vars with minval and maxval
                spec["translation_vars"].update(
                    {
                        "minval": self.minval,
                        "maxval": self.maxval,
                    }
                )
                # Only call _plot_raster & _colorbar if we have valid colormap data
                if spec["cmap"] is not None and spec["norm"] is not None:
                    self._plot_raster(cmap=spec["cmap"], norm=spec["norm"])
                    if simple_ticks:
                        spec["ticks"] = [0, 100]
                        spec["tick_labels"] = translations[language]["map_general"][
                            "colorbar_ticks_high_low"
                        ]
                    self._colorbar(
                        ticks=spec["ticks"],
                        tick_labels=spec["tick_labels"],
                        label=spec["label_cmap"],
                        cmap=spec["cmap"],
                        norm=spec["norm"],
                        minor_ticks=spec["minor_ticks"],
                    )
            # shape plotting
            if spec["shape_path"]:
                self._read_shape(shp_path=spec["shape_path"])
                self._plot_shape(spec=spec)

            # title generation
            letter_prefix: Optional[str] = None
            text_prefix: Optional[str] = None
            if mode == "double":
                letter_prefix = f"$\\mathbf{{{next(titles_letter)}}}$"
                if region_title == True:
                    text_prefix = translate(
                        translations,
                        language,
                        "map_general",
                        "double_title_prefix_region",
                        **spec["translation_vars"],
                    )  # type: ignore
                elif region_title == False:
                    text_prefix = translate(
                        translations,
                        language,
                        "map_general",
                        "double_title_prefix_energy",
                        **spec["translation_vars"],
                    )  # type: ignore

            self._set_title(
                spec=spec,
                language=language,
                loc=loc,
                letter_prefix=letter_prefix,
                text_prefix=text_prefix,  # type: ignore
            )

            # add category coding legend for comparison plots
            if kind == "comparison":
                if comparison_legend:
                    self._annotate_categories(language)
                    self._add_category_coding_legend()

            self._plot_aoi(language)
            if plot_county:
                self._plot_aoi_county(language)
            if plot_wea_zones:
                self._plot_wind_zones(language)
            if plot_texc:
                self._plot_texc(language)
            if plot_wea:
                self._plot_wea(language)
            self._plot_cities()

            self._xy_labels_ticks()
            self._north_arrow()
            self._inset_map()
            self._scalebar()
            self._annotate_crs()
            self._add_legend()
            self.ax.spines[:].set_visible(False)

        if mode == "single":
            plt.tight_layout()

        self._save_fig(kind=kind, save=save, **context)  # type: ignore

        plt.show()

        end_time = time.perf_counter()
        print(f"plot completed in {end_time - start_time:0.2f} seconds")

        # Turn off LaTeX rendering for the rest of the script
        rcParams["text.usetex"] = False
