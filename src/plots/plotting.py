# plotting.py

import inspect
import string
import time
import warnings
import numpy as np
import matplotlib as mpl
import matplotlib.patches as mpatches
import geopandas as gpd
import pandas as pd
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
    fontsizes_comparison_legend,
)


class Plotting:
    def __init__(self, main: "Main"):
        self.main = main

    def _resolve_plot_spec(self, kind: PlotKind, **kwargs) -> Dict:
        """Resolve plot specifications based on plot kind and parameters.

        Parameters
        ----------
        kind : PlotKind
            Type of plot (landscape, category, field, id_nr, cluster, mean,
            restriction, agreement, match, or comparison).

        Returns
        -------
        Dict
            Plot specification dictionary with keys: raster_path, shape_path, cmap,
            norm, ticks, tick_labels, minor_ticks, label_cmap, label_set, title_key,
            translation_vars, shape_color, legend_items, legend_mode.

        Raises
        ------
        ValueError
            If required parameter 'landscape' is missing when kind='landscape'.
        ValueError
            If required parameter 'category' is missing when kind='category'.
        ValueError
            If required parameter 'field' is missing when kind='field'.
        ValueError
            If required parameter 'cluster' is missing when kind='cluster'.
        ValueError
            If required parameter 'restriction' is missing when kind='restriction'.
        ValueError
            If required parameter 'level' is missing when kind='restriction'.
        ValueError
            If required parameter 'agreement' is missing when kind='agreement'.
        """
        mode = kwargs.get("mode")
        spec = {
            "raster_path": None,
            "shape_path": None,
            "cmap": None,
            "colorbar_orientation": "horizontal",
            "norm": None,
            "ticks": None,
            "tick_labels": None,
            "minor_ticks": None,
            "label_colorbar": "",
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
        comparison = kwargs.get("comparison")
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
            spec["label_colorbar"] = translations[language]["map_general"]["colorbar"]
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
                n_category = self.main.data.get_count(f"{kind}")[category]  # type: ignore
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
            spec["label_colorbar"] = translations[language]["map_general"][
                f"colorbar_{kind}"
            ]
            spec["translation_vars"] = {"samplesize": self.main.data.samplesize}

        elif kind == "match":
            spec["raster_path"] = self.main.paths.comparison_match_simple_out(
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
            spec["label_colorbar"] = ""
            spec["translation_vars"] = {"samplesize": self.main.data.samplesize}

        elif kind == "comparison":
            if comparison is None:
                raise ValueError(
                    "comparison parameter is required when kind='comparison'"
                )
            path_method_name = f"comparison_out_{comparison}"
            path_method = getattr(self.main.paths, path_method_name)
            spec["raster_path"] = path_method(energy, scenario)
            spec["cmap"], spec["norm"], numeric_ticks, tick_labels = (
                self._define_custom_colormap()
            )
            spec["colorbar_orientation"] = "vertical"
            spec["tick_labels"] = tick_labels
            # Calculate midpoints from numeric values for tick positions
            ticks = np.array(numeric_ticks)
            midpoints = (ticks[:-1] + ticks[1:]) / 2
            midpoints = np.append(midpoints, ticks[-1] + 0.5)
            spec["ticks"] = midpoints.tolist()
            spec["label_set"] = f"map_{kind}"
            # spec["label_colorbar"] = translations[language][f"map_{kind}"]["colorbar_label"]
            spec["label_colorbar"] = translate(
                translations,
                language,
                f"map_{kind}",
                "colorbar_label",
                energy_name=translations[language]["energy_name"][energy],
            )
            spec["translation_vars"] = {"samplesize": self.main.data.samplesize}

            # Update title_key for triple mode to include comparison type
            if mode == "triple":
                spec["title_key"] = f"title_triple_{comparison}"

        # add base variables for every plot
        energy_name = translations[language]["energy_name"][energy]

        base_vars = {
            "energy_name": energy_name,
            "region": self.main.region,
        }

        spec["translation_vars"].update(base_vars)

        if mode == "double":
            double_title = translations[language][spec["label_set"]].get("title_double")
            if double_title is None:
                spec["title_key"] = "title_single"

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

    def get_raster_min_max(
        self,
        *,
        kind: PlotKind,
        mode: Literal["single", "double", "triple"] = "single",
        energy: Optional[str] = None,
        language: str = "en",
        landscape: Optional[str] = None,
        category: Optional[str] = None,
        field: Optional[str] = None,
        id_nr: Optional[str] = None,
        cluster: Optional[str] = None,
        restriction: Optional[str] = None,
        level: Optional[str] = None,
        agreement: Optional[str] = None,
        comparison: Optional[str] = None,
        scenario: Optional[str] = None,
    ) -> pd.DataFrame:
        """Read min/max values for the raster(s) selected by a plot configuration.

        Accepts the plot type and data-selection arguments used by `plot`, but does
        not create or display a figure. Double and triple modes return one row per
        subplot.

        Parameters
        ----------
        kind, mode, energy, language, and data-selection arguments
            Use the same values as for `plot`. Visual-only options are not needed.

        Returns
        -------
        pd.DataFrame
            One row per raster with its plot context, raster path, `minval`, and
            `maxval`.

        Raises
        ------
        ValueError
            If the plot mode is invalid, required plot arguments are missing, or the
            selected plot kind does not use a raster.
        """
        if mode not in ["single", "double", "triple"]:
            raise ValueError(
                f"Unknown mode '{mode}'. Choose 'single', 'double', or 'triple'."
            )
        if mode == "single":
            if energy is None:
                raise ValueError("energy parameter is required for mode='single'")
            energies = [energy]
            comparisons = [comparison]
        elif mode == "double":
            if energy is not None:
                raise ValueError("For mode='double', do not specify energy parameter")
            energies = self.main.energy
            comparisons = [comparison] * len(energies)
        else:
            if kind != "comparison":
                raise ValueError(
                    "mode='triple' is only supported for kind='comparison'"
                )
            if energy is None:
                raise ValueError("energy parameter is required for mode='triple'")
            energies = [energy, energy, energy]
            comparisons = ["full", "match", "nomatch"]

        raster_ranges = []
        for energy_iter, comparison_iter in zip(energies, comparisons):
            context = {
                "energy": energy_iter,
                "mode": mode,
                "language": language,
                "landscape": landscape,
                "category": category,
                "field": field,
                "id_nr": id_nr,
                "cluster": cluster,
                "restriction": restriction,
                "level": level,
                "agreement": agreement,
                "comparison": comparison_iter,
                "scenario": scenario,
            }
            spec = self._resolve_plot_spec(kind, **context)
            raster_path = spec["raster_path"]
            if not raster_path:
                raise ValueError(f"kind='{kind}' does not use a raster.")

            with rio.open(raster_path) as src:
                raster = src.read(1)
            raster_ranges.append(
                {
                    "region": self.main.region,
                    "kind": kind,
                    "mode": mode,
                    "energy": energy_iter,
                    "comparison": comparison_iter,
                    "minval": round(float(np.nanmin(raster)), 2),
                    "maxval": round(float(np.nanmax(raster)), 2),
                }
            )

        return pd.DataFrame.from_records(raster_ranges)

    def _define_custom_colormap(self):
        # method_name = f"comparison_out_{comparison}"
        # method = getattr(self.main.paths, method_name)
        # # Define the fixed color mapping
        # with rio.open(method(energy, scenario)) as src:
        #     encoded_raster = src.read(1)

        # unique_values = np.unique(encoded_raster)
        # unique_values = unique_values[
        #     unique_values != src.nodata
        # ]  # remove nodata from list

        # Ensure values are sorted and mapped correctly
        # sorted_values = sorted(unique_values)
        sorted_values = [11, 12, 13, 21, 22, 23, 31, 32, 33]
        color_list = [category_colors[val] for val in sorted_values]
        custom_cmap = ListedColormap(color_list)
        # Add one more boundary than the number of unique values
        boundaries = np.append(sorted_values, sorted_values[-1] + 1)
        norm = BoundaryNorm(boundaries, custom_cmap.N, clip=True)
        # Format double-digit values as "X/Y" strings (e.g., 33 → "3/3")
        # tick_labels = ["|".join(str(val)) for val in sorted_values]

        dict_labels = {
            11: "EXC - EXC",
            12: "EXC - RES",
            13: "EXC - FREE",
            21: "RES - EXC",
            22: "RES - RES",
            23: "RES - FREE",
            31: "FREE - EXC",
            32: "FREE - RES",
            33: "FREE - FREE",
        }

        tick_labels = [dict_labels[val] for val in sorted_values]

        return custom_cmap, norm, sorted_values, tick_labels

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
            interpolation="nearest",  # set interpolation to nearest for sharp edges
            # origin="upper",  # set origin to upper to match raster orientation
            # aspect="equal",  # set aspect to equal to maintain correct spatial proportions
        )

    def _colorbar(
        self,
        *,
        ticks: Sequence[float | int],
        tick_labels: str | Sequence[str],
        label: str | Sequence[str],
        cmap,
        norm,
        orientation: Literal["vertical", "horizontal"] = "horizontal",
        minor_ticks: Optional[Sequence[float | int]] = None,
    ) -> None:
        cmap = cmap
        norm = norm
        ticks = ticks
        tick_labels = tick_labels
        label = label

        if orientation == "horizontal":
            width = "100%"
            height = "2.5%"
            loc = "lower center"
            borderpad = -3
            tick_length_major = 7
            tick_width_major = 1
            tick_length_minor = 4
            tick_width_minor = 1

        if orientation == "vertical":
            width = "6.5%"
            height = "60%"
            loc = "upper left"  # Anchor the upper corner of colorbar to bbox_to_anchor position
            bbox_to_anchor = (
                1.10,
                -0.025,
                1,
                1,
            )  # (x, y, width, height) - x controls horizontal offset, y controls vertical position
            borderpad = (
                0  # Not used when bbox_to_anchor is specified, but must be numeric
            )
            tick_length_major = 0
            tick_width_major = 0
            tick_length_minor = 0
            tick_width_minor = 0

        pad = 10  # padding od colorbar title

        cbax = inset_axes(
            self.ax,
            width=width,
            height=height,
            loc=loc,
            bbox_to_anchor=bbox_to_anchor if orientation == "vertical" else None,
            bbox_transform=self.ax.transAxes if orientation == "vertical" else None,
            borderpad=borderpad,
        )

        # Check if this is categorical data (using BoundaryNorm)
        is_categorical = isinstance(norm, BoundaryNorm)

        # Only set label parameter for horizontal orientation
        colorbar_label = label if orientation == "horizontal" else ""

        self.cbar = self.fig.colorbar(
            mpl.cm.ScalarMappable(norm=norm, cmap=cmap),  # type: ignore
            cax=cbax,
            orientation=orientation,
            label=colorbar_label,
        )
        if orientation == "vertical":

            edge_color = "white"
            edge_linewidth = 7.5

            # Customize edge appearance for categorical colorbars
            if is_categorical and self.cbar.solids is not None:
                self.cbar.solids.set_edgecolor(edge_color)
                self.cbar.solids.set_linewidth(edge_linewidth)

        # Manually set the tick positions
        self.cbar.set_ticks(ticks)
        self.cbar.set_ticklabels(tick_labels)

        if minor_ticks:
            self.cbar.ax.tick_params(which="minor", length=5, width=1.5, color="black")
            self.cbar.set_ticks(minor_ticks, minor=True)

        cbax.tick_params(
            which="major",
            labelsize=fontsizes_map["colorbar_ticks"],
            length=tick_length_major,
            width=tick_width_major,
        )
        cbax.tick_params(
            which="minor",
            labelsize=fontsizes_map["colorbar_ticks"],
            length=tick_length_minor,
            width=tick_width_minor,
        )

        # Set label position based on orientation
        if orientation == "horizontal":
            self.cbar.set_label(
                label, fontsize=fontsizes_map["colorbar_label"], labelpad=pad  # type: ignore
            )
        elif orientation == "vertical":
            # Place label on top for vertical colorbar (left-aligned)
            cbax.set_title(
                label, fontsize=fontsizes_map["colorbar_label"], pad=pad, loc="left"  # type: ignore
            )

        # Set the linewidth and color of the colorbar frame
        if orientation == "horizontal":
            for spine in cbax.spines.values():
                spine.set_linewidth(1)  # Set the desired linewidth here
                spine.set_edgecolor("black")  # Set the desired edge color here
        elif orientation == "vertical":
            for spine in cbax.spines.values():
                spine.set_visible(False)  # Remove outline for vertical colorbar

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

    def _add_comparison_matrix_legend(
        self,
        language: str,
        handles: Sequence[mpatches.Patch | mlines.Line2D],
        comparison_counts: np.ndarray,
        map_axes: Sequence[Axes],
    ) -> None:
        category_codes = [3, 2, 1]
        matrix_translations = translations[language]["map_comparison"]
        category_labels = matrix_translations["matrix_categories"]

        cell_colours = [
            [
                category_colors[planning * 10 + stakeholder]
                for stakeholder in category_codes
            ]
            for planning in category_codes
        ]
        legend_ax = self.fig.add_axes([0.69, 0.27, 0.15, 0.61])
        legend_ax.set_axis_off()
        table_bbox = [0.30, 0.24, 0.70, 0.55]
        cell_text = [[""] * 3 for _ in range(3)]
        table_colours = [["white"] * 3 for _ in range(3)]
        table = legend_ax.table(
            cellText=cell_text,
            cellColours=table_colours,
            cellLoc="center",
            bbox=table_bbox,
        )
        table.auto_set_font_size(False)
        table.set_zorder(10)
        for cell in table.get_celld().values():
            cell.set_edgecolor("none")
            cell.set_linewidth(0)

        fill_scale = np.sqrt(0.33)
        cell_width = table_bbox[2] / 3
        cell_height = table_bbox[3] / 3
        cell_inset_x = cell_width * (1 - fill_scale) / 2
        cell_inset_y = cell_height * (1 - fill_scale) / 2
        for row, (label, colours) in enumerate(zip(category_labels, cell_colours)):
            restriction_code = category_codes[row]
            row_y = table_bbox[1] + (2 - row + 0.5) * cell_height
            legend_ax.text(
                table_bbox[0] - 0.025,
                row_y,
                label,
                transform=legend_ax.transAxes,
                ha="center",
                va="center",
                rotation=90,
                fontsize=fontsizes_comparison_legend["categories"],
                zorder=12,
            )
            for column, colour in enumerate(colours):
                x = table_bbox[0] + column * cell_width + cell_inset_x
                y = table_bbox[1] + (2 - row) * cell_height + cell_inset_y
                legend_ax.add_patch(
                    mpatches.Rectangle(
                        (x, y),
                        cell_width * fill_scale,
                        cell_height * fill_scale,
                        transform=legend_ax.transAxes,
                        facecolor=colour,
                        edgecolor="none",
                        linewidth=0,
                        zorder=11,
                    )
                )
                survey_code = category_codes[column]
                count_y = table_bbox[1] + (2 - row) * cell_height + cell_inset_y / 2
                legend_ax.text(
                    table_bbox[0] + (column + 0.5) * cell_width,
                    count_y,
                    f"{comparison_counts[restriction_code - 1, survey_code - 1]:,}",
                    transform=legend_ax.transAxes,
                    ha="center",
                    va="center",
                    fontsize=fontsizes_comparison_legend["counts"],
                    color="black",
                    zorder=12,
                )
        for column, label in enumerate(category_labels):
            column_x = table_bbox[0] + (column + 0.5) * cell_width
            legend_ax.text(
                column_x,
                table_bbox[1] + table_bbox[3] + 0.02,
                label,
                transform=legend_ax.transAxes,
                ha="center",
                va="bottom",
                fontsize=fontsizes_comparison_legend["categories"],
                zorder=12,
            )

        legend_ax.text(
            0.14,
            0.97,
            matrix_translations["matrix_title"],
            transform=legend_ax.transAxes,
            ha="left",
            va="bottom",
            fontsize=fontsizes_comparison_legend["title"],
            zorder=12,
        )
        legend_ax.text(
            table_bbox[0] + table_bbox[2] / 2,
            0.87,
            matrix_translations["matrix_column_header"],
            transform=legend_ax.transAxes,
            ha="center",
            va="bottom",
            fontsize=fontsizes_comparison_legend["axes"],
            zorder=12,
        )
        legend_ax.text(
            0.16,
            table_bbox[1] + table_bbox[3] / 2,
            matrix_translations["matrix_row_header"],
            transform=legend_ax.transAxes,
            ha="center",
            va="center",
            rotation=90,
            fontsize=fontsizes_comparison_legend["axes"],
            zorder=12,
        )
        legend_ax.text(
            0.14,
            0.12,
            translations[language]["map"]["legend"],
            transform=legend_ax.transAxes,
            ha="left",
            va="bottom",
            fontsize=fontsizes_comparison_legend["title"],
            zorder=12,
        )
        legend_ax.legend(
            handles=handles,
            loc="upper left",
            bbox_to_anchor=(
                0.14,
                0.10,
            ),
            frameon=False,
            fontsize=fontsizes_map["legend"],
            borderaxespad=0,
            ncol=1,
        )
        legend_position = legend_ax.get_position()
        self.fig.canvas.draw()
        renderer = self.fig.canvas.get_renderer()
        map_bottom = min(ax.get_window_extent(renderer).y0 for ax in map_axes)
        map_bottom_y = self.fig.transFigure.inverted().transform((0, map_bottom))[1]
        notation_box = self.fig.text(
            legend_position.x0 + 0.14 * legend_position.width,
            map_bottom_y,
            "\n".join(matrix_translations["matrix_notes"]),
            transform=self.fig.transFigure,
            ha="left",
            va="bottom",
            fontsize=fontsizes_comparison_legend["notes"],
            bbox={
                "boxstyle": "square,pad=0.35",
                "facecolor": "white",
                "edgecolor": "none",
                "linewidth": 0,
            },
            zorder=20,
        )
        self.fig.canvas.draw()
        renderer = self.fig.canvas.get_renderer()
        notation_bbox = notation_box.get_bbox_patch().get_window_extent(renderer)
        # Align the padded box itself, not just the text baseline, with the map edge.
        anchor_display = self.fig.transFigure.transform(notation_box.get_position())
        aligned_position = self.fig.transFigure.inverted().transform(
            (anchor_display[0], anchor_display[1] + map_bottom - notation_bbox.y0)
        )
        notation_box.set_position(aligned_position)
        # _save_fig uses a tight bounding box; include the note to prevent regional cropping.
        notation_box.set_in_layout(True)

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
            full_title += f"{text_prefix}"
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
        mode: Literal["single", "double", "triple"] = "single",
        save: bool = False,
        **kwargs,
    ) -> None:
        if save:
            save_fn = self.main.paths._map_out(
                kind=kind,
                energy=kwargs.get("energy"),
                language=kwargs.get("language", "en"),
                mode=mode,
                # Pass all optional parameters
                landscape=kwargs.get("landscape"),
                category=kwargs.get("category"),
                field=kwargs.get("field"),
                id_nr=kwargs.get("id_nr"),
                cluster=kwargs.get("cluster"),
                restriction=kwargs.get("restriction"),
                level=kwargs.get("level"),
                agreement=kwargs.get("agreement"),
                comparison=kwargs.get("comparison"),
                scenario=kwargs.get("scenario"),
            )
            print(f"Saving plot to {save_fn}")
            plt.savefig(save_fn, dpi=dpi, bbox_inches="tight")

    def plot(
        self,
        *,
        kind: PlotKind,
        mode: Literal["single", "double", "triple"] = "single",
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
        comparison: Optional[str] = None,
        # design options
        plot_county: bool = False,
        plot_texc: bool = True,
        plot_wea: bool = False,
        plot_wea_zones: bool = False,
        simple_ticks: bool = False,
        region_title: bool = True,
        comparison_legend: bool = True,
        full_frame: bool = False,
        # scenario selection (optional)
        scenario: Optional[str] = None,
        # save option
        save: bool = False,
    ) -> None:
        """Generate comprehensive cartographic maps with customizable data layers and overlays.

        Creates publication-ready maps for renewable energy spatial planning with support
        for single or side-by-side comparison layouts. Automatically handles raster or
        vector data visualization, applies appropriate colormaps and normalizations, adds
        cartographic elements (north arrow, scalebar, inset overview map), and overlays
        contextual features like boundaries, exclusion zones, and existing installations.
        Supports multilingual labels and customizable styling options.

        The method orchestrates multiple plotting steps: resolves plot specifications based
        on kind and parameters, loads and visualizes raster/vector data, adds colorbars
        and legends, overlays contextual layers (AOI boundaries, cities, exclusion zones,
        wind plants), includes standard cartographic elements, and optionally saves the
        figure to disk. Uses LaTeX rendering for enhanced typography.

        Parameters
        ----------
        kind : PlotKind
            Type of plot to generate. Supported values: "landscape" (landscape quality
            assessment), "category" (demographic category), "field" (survey field), "id_nr"
            (individual respondent), "cluster" (respondent cluster), "mean" (overall mean),
            "restriction" (planning restrictions), "agreement" (stakeholder agreement),
            "match" (planning vs stakeholder match), "comparison" (category comparison).
        mode : Literal["single", "double", "triple"]
            Layout mode. "single" creates one subplot for a specified energy type. "double"
            creates two side-by-side subplots for wind and PV comparison with synchronized
            styling and shared legends. "triple" creates three side-by-side subplots showing
            comparison_full, comparison_match, and comparison_nomatch (only for kind="comparison"),
            with colorbar and map elements displayed only on the rightmost subplot.
        energy : Optional[str], optional
            Energy type identifier ("wind" or "pv"). Required when mode="single" or mode="triple"
            to specify which energy type to visualize. Must be None when mode="double" (automatically
            uses both energy types from self.main.energy). Default is None.
        language : str, optional
            Language code for labels, titles, and legends. Supported: "en" (English) or
            "de" (German). Affects all text elements including colorbar labels, legend
            entries, titles, and annotations. Default is "en".
        landscape : Optional[str], optional
            Landscape identifier for kind="landscape" plots. Specifies which landscape
            quality assessment to visualize. Required when kind="landscape", ignored
            otherwise. Default is None.
        category : Optional[str], optional
            Category identifier for kind="category" plots. Specifies which
            survey respondent category to visualize. Required when kind="category", ignored
            otherwise. Default is None.
        field : Optional[str], optional
            Survey field identifier for kind="field" plots. Specifies which survey field
            to visualize. Required when kind="field", ignored otherwise. Default is None.
        id_nr : Optional[str], optional
            Individual respondent ID for kind="id_nr" plots. Visualizes preferences for
            a specific survey respondent. Required when kind="id_nr", ignored otherwise.
            Default is None.
        cluster : Optional[str], optional
            Cluster identifier for kind="cluster" plots. Specifies which respondent cluster
            from hierarchical clustering analysis to visualize. Required when kind="cluster",
            ignored otherwise. Default is None.
        restriction : Optional[str], optional
            Restriction type for kind="restriction" plots. Supported values: "exc" (exclusion
            areas only), "res" (restricted areas only), "free" (areas free of restrictions),
            "merged" (all restriction categories with color coding). Required when
            kind="restriction", ignored otherwise. Default is None.
        level : Optional[str], optional
            Restriction level for kind="restriction" plots. Specifies the
            level. Required when kind="restriction", ignored
            otherwise. Default is None.
        agreement : Optional[str], optional
            Agreement type for kind="agreement" plots. Specifies which stakeholder agreement
            metric to visualize (e.g., agreement on exclusion areas, restricted areas, or
            merged agreement). Required when kind="agreement", ignored otherwise. Default
            is None.
        plot_county : bool, optional
            If True, overlays county boundaries with black outline on the map. Useful for
            showing administrative subdivisions within the study region. Adds county boundary
            to legend. Default is False.
        plot_texc : bool, optional
            If True, overlays total exclusion zones (areas excluded from renewable energy
            development) as grey shaded areas. These represent hard constraints from planning
            law. Adds exclusion zones to legend. Default is True.
        plot_wea : bool, optional
            If True, overlays existing wind energy plants (WEA) as red circular markers with
            black outline. Shows spatial distribution of current installations. Adds WEA
            marker to legend. Default is False.
        plot_wea_zones : bool, optional
            If True, overlays wind suitability zones with hatched pattern and colored outline.
            Shows designated areas for wind energy development. Only available for regions
            with defined suitability zones; issues warning if unavailable. Adds suitability
            zones to legend. Default is False.
        simple_ticks : bool, optional
            If True, simplifies colorbar tick labels to show only "Low" and "High" instead
            of numeric values. Useful for simplified visual communication focusing on relative
            patterns rather than absolute values. Default is False.
        region_title : bool, optional
            For mode="double" only: controls title prefix format. If True, uses region name
            as prefix (e.g., "Region Name - Wind"). If False, uses energy type as prefix
            (e.g., "Wind Energy - Region Name"). Ignored for mode="single". Default is True.
        comparison_legend : bool, optional
            For mode="triple" comparison plots: if True, displays a 3x3 category matrix
            with restriction categories as rows, survey categories as columns, and pixel
            counts in each cell, replacing the categorical colorbar. If False, keeps the
            colorbar instead.
            Ignored for other modes. Default is True.
        scenario : Optional[str], optional
            Scenario identifier for selecting alternative planning scenarios. Used to load
            scenario-specific raster or vector data files. If None, uses default/baseline
            scenario. Default is None.
        save : bool, optional
            If True, saves the figure to disk at the path determined by self.main.paths._map_out()
            with high DPI (defined in plotting_constants.dpi) and tight bounding box. File
            format and location determined automatically. If False, only displays the figure.
            Default is False.

        Raises
        ------
        ValueError
            If mode is not "single", "double", or "triple".
        ValueError
            If mode="single" or mode="triple" and energy parameter is None (energy type
            must be specified for these modes).
        ValueError
            If mode="double" and energy parameter is not None (energy type is determined
            automatically for double-subplot mode).
        ValueError
            If mode="triple" and kind is not "comparison" (triple mode only supports
            comparison plots).
        ValueError
            If required parameters for specific plot kinds are missing (e.g., landscape
            parameter missing when kind="landscape", restriction and level parameters
            missing when kind="restriction").

        Notes
        -----
        The method temporarily enables LaTeX text rendering for enhanced typography and then
        disables it after plotting. Each overlay layer is added with appropriate z-order to
        ensure correct layering (e.g., cities and labels appear above raster data).

        For double-subplot mode, the method iterates through both energy types (wind and PV)
        and creates synchronized visualizations with consistent styling. Letter prefixes
        (A, B) are automatically added to subplot titles.

        For triple-subplot mode, the method creates three side-by-side comparison maps showing
        comparison_full, comparison_match, and comparison_nomatch. The colorbar, legend, north
        arrow, scalebar, inset map, and CRS annotation are only displayed on the rightmost subplot
        to avoid redundancy. Letter prefixes (A, B, C) are automatically added to subplot titles.

        Cartographic elements are positioned using region-specific logic (self.main.short)
        to avoid overlapping with data features. The inset overview map shows the study
        region's location within Germany as a red highlighted area.

        Execution time is measured and printed after completion for performance monitoring.

        Examples
        --------
        Create a single landscape quality map for wind energy:

            self.plot(kind="landscape", mode="single", energy="wind",
                      landscape="agricultural", save=True)

        Create side-by-side comparison of restriction categories:

            self.plot(kind="restriction", mode="double", restriction="merged",
                      level="federal", plot_wea=True, save=True)

        Create agreement visualization with simplified colorbar:

            self.plot(kind="agreement", mode="single", energy="pv",
                      agreement="exc", simple_ticks=True, language="de")

        Create triple comparison plot showing full, match, and nomatch:

            self.plot(kind="comparison", mode="triple", energy="wind",
                      save=True, language="en")
        """
        start_time = time.perf_counter()
        # Temporarily enable LaTeX rendering for this plot
        rcParams["text.usetex"] = True  # Turn on LaTeX rendering
        rcParams["font.family"] = "sans-serif"
        rcParams["font.serif"] = ["DejaVu Sans"]

        # Validate mode
        if mode not in ["single", "double", "triple"]:
            raise ValueError(
                f"Unknown mode '{mode}'. Choose 'single', 'double', or 'triple'."
            )

        # Validate energy parameter
        if mode == "single" and energy is None:
            raise ValueError("energy parameter is required for mode='single'")
        if mode == "double" and energy is not None:
            raise ValueError("For mode='double', do not specify energy parameter")
        if mode == "triple":
            if kind != "comparison":
                raise ValueError(
                    "mode='triple' is only supported for kind='comparison'"
                )
            if energy is None:
                raise ValueError("energy parameter is required for mode='triple'")

        if mode == "single":
            self.fig, self.ax = self._subplot()
            axes = [self.ax]  # unify handling of axes in loop
            energies = [energy]
            comparisons_list = [comparison]
            loc = "center"
        elif mode == "double":
            self.fig, axes = plt.subplots(
                1, 2, figsize=(20, 10), constrained_layout=True
            )
            energies = self.main.energy  # e.g. ['wind', 'pv']
            comparisons_list = [comparison, comparison]
            loc = "left"
        elif mode == "triple":
            figsize = (32, 10) if comparison_legend else (25, 10)
            subplot_wspace = 0.08 if self.main.short == "lauspree" else 0.04
            self.fig, axes = plt.subplots(
                1, 3, figsize=figsize, gridspec_kw={"wspace": subplot_wspace}
            )
            energies = [energy, energy, energy]  # Same energy for all three
            comparisons_list = ["full", "match", "nomatch"]
            loc = "left"
        else:
            raise ValueError("Unknown mode. Choose 'single', 'double', or 'triple'.")

        titles_letter = iter(string.ascii_uppercase)
        comparison_legend_handles: list[mpatches.Patch | mlines.Line2D] = []
        comparison_matrix_counts: Optional[np.ndarray] = None

        for idx, (ax, energy_iter, comparison_iter) in enumerate(
            zip(axes, energies, comparisons_list)
        ):
            self.ax = ax  # Assign the current axis to self.ax for compatibility with existing methods
            self.handles = []  # Reset handles at the start of each subplot

            # Determine if this is the last (rightmost) subplot
            is_last_subplot = idx == len(axes) - 1

            context = dict(
                energy=energy_iter,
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
                comparison=comparison_iter,
                scenario=scenario,
            )

            spec = self._resolve_plot_spec(kind, **context)
            # raster plotting
            if spec["raster_path"]:
                self._read_raster(raster_path=spec["raster_path"])
                if (
                    mode == "triple"
                    and comparison_legend
                    and comparison_iter == "full"
                ):
                    encoded_counts = np.bincount(self.raster.ravel(), minlength=100)
                    comparison_matrix_counts = np.array(
                        [
                            [
                                encoded_counts[restriction_code * 10 + survey_code]
                                for survey_code in (1, 2, 3)
                            ]
                            for restriction_code in (1, 2, 3)
                        ],
                        dtype=np.int64,
                    )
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
                    # Only add colorbar on last subplot for triple mode, always for other modes
                    if mode != "triple" or (is_last_subplot and not comparison_legend):
                        self._colorbar(
                            ticks=spec["ticks"],
                            tick_labels=spec["tick_labels"],
                            label=spec["label_colorbar"],
                            cmap=spec["cmap"],
                            norm=spec["norm"],
                            orientation=spec["colorbar_orientation"],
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
            elif mode == "triple":
                letter_prefix = f"$\\mathbf{{{next(titles_letter)}}}$"

            self._set_title(
                spec=spec,
                language=language,
                loc=loc,
                letter_prefix=letter_prefix,
                text_prefix=text_prefix,  # type: ignore
            )

            # Always plot raster data and AOI boundaries on all subplots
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

            # Map elements placement for triple mode
            if mode == "triple":
                # Inset map and CRS annotation on leftmost subplot
                if idx == 0:
                    self._inset_map()
                    self._annotate_crs()
                    if comparison_legend:
                        comparison_legend_handles = self.handles.copy()
                    else:
                        self._add_legend()
                # North arrow, scalebar, and legend on rightmost subplot
                if is_last_subplot:
                    self._north_arrow()
                    self._scalebar()

            else:
                # All elements for single and double modes
                self._north_arrow()
                self._inset_map()
                self._scalebar()
                self._annotate_crs()
                self._add_legend()

            # Hide spines for all modes
            self.ax.spines[:].set_visible(False)

        if mode == "single":
            plt.tight_layout()
        elif mode == "triple":
            if comparison_legend:
                self.fig.subplots_adjust(
                    left=0.04,
                    right=0.69,
                    top=0.88,
                    bottom=0.11,
                    wspace=subplot_wspace,
                )
                if comparison_matrix_counts is None:
                    raise RuntimeError(
                        "Could not derive the comparison matrix counts from the full raster."
                    )
                self._add_comparison_matrix_legend(
                    language,
                    comparison_legend_handles,
                    comparison_matrix_counts,
                    list(axes),
                )
            else:
                plt.tight_layout(pad=0.5, w_pad=0.5)
                if self.main.short == "lauspree":
                    self.fig.subplots_adjust(wspace=subplot_wspace)

        save_context = {key: value for key, value in context.items() if key != "mode"}
        self._save_fig(kind=kind, mode=mode, save=save, **save_context)  # type: ignore

        plt.show()

        end_time = time.perf_counter()
        print(f"plot completed in {end_time - start_time:0.2f} seconds")

        # Turn off LaTeX rendering for the rest of the script
        rcParams["text.usetex"] = False
