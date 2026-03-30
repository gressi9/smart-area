# modules/toniplot.py

import warnings
import geopandas as gpd
import time
from collections import OrderedDict
import matplotlib.pyplot as plt
import matplotlib as mpl
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
import matplotlib.image as img
import textwrap
import math
from pathlib import Path
from core.utils import check_input, check_existing_directory
from plots.plotting_constants import (
    fp_north_arrow,
    fp_shape_ger,
    dpi,
    fontsizes_lq_plots,
)
from core.translations import translate, translations

from typing import List, TYPE_CHECKING, Optional, Union

from pipeline import pipeline_step

if TYPE_CHECKING:
    from src.main import Main


class Plotting:
    def __init__(self, main: "Main") -> None:
        self.main = main
        self.position_north_arrow = "upper right"
        self.position_inset_map = "upper left"
        self.energy_dict = {
            "wind": "Windenergie",
            "pv": "Photovoltaik",
        }

    def get_shp_list(self) -> List[Path]:
        """Retrieve and prepare a list of spatial data files in GeoJSON format.

        Searches for shapefiles (.shp) and GeoJSON files (.geojson) in the configured
        input directories. If shapefiles are found, they are automatically converted to
        GeoJSON format for consistent downstream processing. This method ensures all
        spatial data is available in a standardized format for plotting and analysis.

        Returns
        -------
        List[Path]
            List of Path objects pointing to GeoJSON files. If shapefiles were found in
            the shapes directory, returns paths to the newly converted GeoJSON files. If
            no shapefiles exist, returns the list of existing GeoJSON files from the
            geojson directory.
        """
        # Extracts list of input shapes and converts them to GeoJSON format.
        shapes_list = []
        shapes_list_shp = list(self.main.paths._shapes.glob("*.shp"))
        shapes_list_geojson = list(self.main.paths._geojson.glob("*.geojson"))
        if shapes_list_shp:
            print(
                f"Found {len(shapes_list_shp)} shape files in {self.main.paths._shapes} that need to be converted to GeoJSON format."
            )
            for shape in shapes_list_shp:
                path = self.shp_to_geojson(shape)
                shapes_list.append(path)
            return shapes_list
        else:
            return shapes_list_geojson

    def shp_to_geojson(
        self, shape_path: Path, output_path: Optional[Path] = None
    ) -> Path:
        """Convert a shapefile to GeoJSON format or return existing GeoJSON file.

        Checks the file extension of the input path and performs conversion if necessary.
        If the file is already in GeoJSON format, returns the original path without
        conversion. If the file is a shapefile (.shp), reads it with geopandas and writes
        it to GeoJSON format in the specified output directory. The converted file retains
        the same base filename with a .geojson extension. This ensures all spatial data is
        available in a standardized format for downstream plotting and analysis workflows.

        Parameters
        ----------
        shape_path : Path
            Path to the input spatial data file. Must have either .shp (shapefile) or
            .geojson extension. For shapefiles, the associated sidecar files (.shx, .dbf,
            .prj, etc.) must be present in the same directory for successful reading.
        output_path : Optional[Path], optional
            Directory where the converted GeoJSON file will be saved. If None, uses
            self.main.paths._geojson as the default output directory. The filename will
            be the same as the input file stem with .geojson extension. By default None.

        Returns
        -------
        Path
            Path to the GeoJSON file. If the input was already GeoJSON, returns the
            original shape_path unchanged. If conversion was performed, returns the path
            to the newly created GeoJSON file in the output directory.

        Raises
        ------
        ValueError
            If shape_path does not have .shp or .geojson extension, indicating an
            unsupported file format.

        Notes
        -----
        The conversion uses geopandas.read_file() to read the shapefile and
        GeoDataFrame.to_file() with driver="GeoJSON" to write the output. All geometry
        types and attributes are preserved during conversion.
        """
        # Converts a shapefile to GeoJSON format if it is a .shp file.
        if not shape_path.suffix in [".shp", ".geojson"]:
            raise ValueError(
                f"Provided shape path {shape_path} is not a valid shapefile or GeoJSON."
            )

        if shape_path.suffix == ".geojson":
            print(f"{shape_path} is already in GeoJSON format. No conversion needed.")
            return shape_path
        else:
            print(f"Converting {shape_path} to GeoJSON...")
            shp_name = shape_path.stem
            if not output_path:
                new_path = self.main.paths._geojson / f"{shp_name}.geojson"
            else:
                new_path = output_path / f"{shp_name}.geojson"
            shp_file = gpd.read_file(shape_path)
            self.main.paths.save_vector(shp_file, new_path, file_format="geojson")
            return new_path

    def selection(
        self,
        direction: Optional[str] = None,
        LQ: Optional[List[str]] = None,
        LS: Optional[List[str]] = None,
        AC: Optional[List[int]] = None,
        all: bool = False,
    ) -> List[str]:
        """Select landscape categories with hierarchical expansion logic for plotting.

        Builds selection lists for Landscape Quality (LQ), Landscape Structure (LS), and
        Area Code (AC) categories with support for hierarchical navigation. The direction
        parameter controls whether to expand the selection upward (to parent categories),
        downward (to child categories), or not at all. This enables flexible filtering for
        landscape visualization, allowing users to plot individual categories or entire
        hierarchical branches. If no parameters are provided, launches an interactive
        prompt to guide user selection. The method validates all inputs against acceptable
        category lists and supports selecting all categories at once.

        Parameters
        ----------
        direction : Optional[str], optional
            Hierarchical selection direction. "up" expands to include all parent categories
            (e.g., selecting an AC includes its LS and LQ parents). "down" expands to include
            all child categories (e.g., selecting an LQ includes all its LS and AC children).
            "none" selects only the specified categories without expansion. If None, prompts
            user interactively. By default None.
        LQ : Optional[List[str]], optional
            List of Landscape Quality category identifiers to select. Must be valid values
            from self.main.ls.valid_lq plus "LQ" for all categories. If None and other
            parameters are also None, triggers interactive prompting. By default None.
        LS : Optional[List[str]], optional
            List of Landscape Structure category identifiers to select. Must be valid values
            from self.main.ls.valid_ls or "all" for all categories. If None and other
            parameters are also None, triggers interactive prompting. By default None.
        AC : Optional[List[int]], optional
            List of Area Code category identifiers to select (as integers). Must be valid
            values from self.main.ls.valid_ac or "all" for all categories. If None and other
            parameters are also None, triggers interactive prompting. By default None.
        all : bool, optional
            If True, selects all categories from all three hierarchical levels (LQ, LS, AC),
            ignoring other parameters and direction. By default False.

        Returns
        -------
        Tuple[List[str], List[str], List[str]]
            Three-element tuple containing (lq_selection, ls_selection, ac_selection) lists.
            Each list contains string identifiers for the selected categories at that
            hierarchical level. Lists may be empty if no categories were selected at that
            level. All lists are guaranteed to be returned even if empty.
        """

        ls_selection, lq_selection, ac_selection = [], [], []

        LQ_acceptable = self.main.ls.valid_lq + ["LQ"]
        LS_acceptable = self.main.ls.valid_ls
        AC_acceptable = self.main.ls.valid_ac

        # Turns input AC to string if not str already.
        if AC != None:
            AC = [str(i) for i in AC]  # type: ignore

        # Check if input of variables is valid
        check_input(
            input_v=str(all),
            input_list=["False", "True"],
            name="all Files?",
            silent=True,
        )
        if not all:
            check_input(
                input_v=LQ,
                input_list=LQ_acceptable,
                name="LQ",
                silent=True,
                none_ok=True,
            )
            check_input(
                input_v=LS,
                input_list=LS_acceptable,
                name="LS",
                silent=True,
                none_ok=True,
            )
            check_input(
                input_v=AC,
                input_list=AC_acceptable,
                name="AC",
                silent=True,
                none_ok=True,
            )
            direction = check_input(
                input_v=direction,  # type: ignore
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
                category = check_input(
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
                    LQ = check_input(
                        name="LQ",
                        input_list=LQ_acceptable,
                        ask_again=True,
                    )  # type: ignore
                    print(f"Selected LQ: {LQ}")

                if category == ["LS"]:
                    LS = check_input(
                        input_list=LS_acceptable,
                        name="LS",
                        ask_again=True,
                    )  # type: ignore
                    print(f"Selected LS: {LS}")

                if category == ["AC"]:
                    AC = check_input(
                        input_list=AC_acceptable,
                        name="AC",
                        ask_again=True,
                    )  # type: ignore
                    print(f"Selected AC: {AC}")

                more = check_input(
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
                list(OrderedDict.fromkeys(LQ)),  # type: ignore
                list(OrderedDict.fromkeys(LS)),  # type: ignore
                list(OrderedDict.fromkeys(AC)),  # type: ignore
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
                            for s in self.main.ls.lq_dict[i]:
                                ls_selection.append(s)
                                for a in self.main.ls.lq_dict[i][s]:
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
                        for q in self.main.ls.lq_dict:
                            if i in self.main.ls.lq_dict[q]:
                                if direction == "down":
                                    ac_selection.extend(
                                        self.main.ls.lq_dict[q][i].keys()
                                    )
                                if direction == "up" and q not in lq_selection:
                                    lq_selection.append(q)

            if AC != None:
                if "all" in AC:
                    ac_selection = AC_acceptable
                else:
                    for i in AC:
                        ac_selection.append(i)
                        if direction == "up":
                            for q in self.main.ls.lq_dict:
                                for s in self.main.ls.lq_dict[q]:
                                    if i in self.main.ls.lq_dict[q][s]:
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

        return lq_selection, ls_selection, ac_selection  # type: ignore

    #############################################################################################################

    def north_arrow(self) -> None:
        # load a png image for the north arrow
        north_arrow_image = img.imread(fp_north_arrow)

        # create an inset axis based on the existing axis for placing the north arrow inside the plot
        if self.position_north_arrow == "lower right":
            ax_north = inset_axes(
                self.main.plot.ax,
                width="5%",
                height="5%",
                loc="lower right",
                bbox_to_anchor=(-0.055, 0.06, 1, 1),
                bbox_transform=self.main.plot.ax.transAxes,
            )
        if self.position_north_arrow == "upper right":
            ax_north = inset_axes(
                self.main.plot.ax,
                width="5%",
                height="5%",
                loc="upper right",
                bbox_to_anchor=(-0.055, 0.015, 1, 1),
                bbox_transform=self.main.plot.ax.transAxes,
            )
        if self.position_north_arrow == "lower left":
            ax_north = inset_axes(
                self.main.plot.ax,
                width="5%",
                height="5%",
                loc="lower left",
                bbox_to_anchor=(0.055, 0.06, 1, 1),
                bbox_transform=self.main.plot.ax.transAxes,
            )
        if self.position_north_arrow == "upper left":
            ax_north = inset_axes(
                self.main.plot.ax,
                width="5%",
                height="5%",
                loc="upper left",
                bbox_to_anchor=(0.055, 0.015, 1, 1),
                bbox_transform=self.main.plot.ax.transAxes,
            )

        ax_north.imshow(north_arrow_image)  # plot north arrow image on inset ax
        ax_north.axis("off")  # turn off all axes and ticks etc. for north arrow

    def inset_map(self) -> None:
        # create an inset axis for placing an overwiew map inside the plot
        if self.position_inset_map == "upper left":
            inset_map = inset_axes(
                self.main.plot.ax,
                width="17.5%",
                height="17.5%",
                loc="upper left",
                bbox_to_anchor=(-0.0225, 0.015, 1, 1),
                bbox_transform=self.main.plot.ax.transAxes,
            )
        if self.position_inset_map == "upper right":
            inset_map = inset_axes(
                self.main.plot.ax,
                width="17.5%",
                height="17.5%",
                loc="upper right",
                bbox_to_anchor=(-0.0225, 0.015, 1, 1),
                bbox_transform=self.main.plot.ax.transAxes,
            )
        if self.position_inset_map == "lower left":
            inset_map = inset_axes(
                self.main.plot.ax,
                width="17.5%",
                height="17.5%",
                loc="lower left",
                bbox_to_anchor=(0.0225, 0.015, 1, 1),
                bbox_transform=self.main.plot.ax.transAxes,
            )
        if self.position_inset_map == "lower right":
            inset_map = inset_axes(
                self.main.plot.ax,
                width="17.5%",
                height="17.5%",
                loc="lower right",
                bbox_to_anchor=(0.0225, 0.015, 1, 1),
                bbox_transform=self.main.plot.ax.transAxes,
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

    def change_position(self, variable: str = None, new_position: str = None):  # type: ignore
        # Change the position of either norht arrow or inset map to customise map

        position_list = ["upper right", "upper left", "lower right", "lower left"]

        variable = check_input(
            input_v=variable,
            input_list=["north arrow", "inset map"],
            name="Variable",
            include_all=False,
        )  # type: ignore
        if variable == "north arrow":
            old_position = self.position_north_arrow
        if variable == "inset map":
            old_position = self.position_inset_map

        print(f"Current position for {variable}: {old_position}")
        valid_list = [i for i in position_list if i != old_position]

        new_position = check_input(
            input_v=new_position,
            input_list=valid_list,  # type: ignore
            name=variable,
            include_all=False,
        )
        if variable == "north arrow":
            self.position_north_arrow = new_position
        else:
            self.position_inset_map = new_position

    def change_dpi(self, new_dpi: Optional[int] = None):
        if new_dpi == None:
            new_dpi = input(
                f"Please enter the new dpi for plots. The current dpi is {dpi}."  # type: ignore
            )  # type: ignore
        print(f"Changed dpi from {dpi} to {new_dpi}.")  # type: ignore
        dpi = new_dpi

    def tick_frequencies(
        self,
        v_min: int,
        v_max: int,
        step_major: int,
        count_minor: Optional[int] = None,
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

    def plot_aoi(self) -> None:
        aoi = gpd.read_file(self.main.paths._aoi)
        color = "black"
        lw = 1.5
        aoi.plot(color="none", lw=lw, edgecolor=color, ax=self.main.plot.ax, zorder=5)
        handle = mpl.patches.Patch(  # type: ignore
            color=color, lw=lw, fill=False, label=f"{self.main.region}"
        )
        self.handles_aoi.append(handle)

    def plot_exc(self, language: str = "de") -> None:
        exc = gpd.read_file(self.main.paths._exc_path)
        exc = exc.to_crs(self.main.crs)
        color = "grey"
        lw = 0
        alpha = 1
        exc.plot(color=color, lw=lw, alpha=alpha, ax=self.main.plot.ax, zorder=4)
        handle = mpl.patches.Patch(  # type: ignore
            color=color,
            lw=lw,
            fill=True,
            alpha=alpha,
            label=translations[language]["map"]["exc"],
        )
        self.handles_aoi.append(handle)

    def add_legend(
        self,
        language: str = "de",
        LQ: bool = False,
    ) -> None:
        # Add the legend to the plot for the shapefiles, handles created above in function
        legend_handles = self.main.plot.handles
        legend_title = translations[language]["map"]["legend"]

        length = len(legend_handles)

        if LQ != True:
            if length < 2:
                handle = mpl.patches.Patch(color=None, lw=0, fill=False, label=None)  # type: ignore

                legend_handles.append(handle)
            if length < 4:
                legend_aoi = plt.legend(
                    handles=self.handles_aoi,
                    title=translations[language]["map"]["aoi"],
                    title_fontsize=fontsizes_lq_plots["legend"],
                    bbox_to_anchor=(1, 0),
                    loc="upper right",
                    alignment="left",
                    frameon=False,
                    fontsize=fontsizes_lq_plots["legend"],
                )

                legend1 = self.main.plot.ax.legend(
                    handles=legend_handles,
                    title=legend_title,
                    title_fontsize=fontsizes_lq_plots["legend"],
                    alignment="left",
                    bbox_to_anchor=(0, 0),
                    loc="upper left",
                    frameon=False,
                    fontsize=fontsizes_lq_plots["legend"],
                )
                self.main.plot.ax.add_artist(legend_aoi)

            else:
                legend_shp = self.main.plot.fig.legend(
                    handles=legend_handles,
                    title=legend_title,
                    title_fontsize=fontsizes_lq_plots["legend"],
                    bbox_to_anchor=(0.9, 0.99),
                    alignment="left",
                    loc="upper left",
                    frameon=False,
                    fontsize=fontsizes_lq_plots["legend"],
                )

                self.main.plot.ax.legend(
                    handles=self.handles_aoi,
                    title=translations[language]["map"]["aoi"],
                    title_fontsize=fontsizes_lq_plots["legend"],
                    alignment="left",
                    bbox_to_anchor=(0, 0),
                    loc="upper left",
                    frameon=False,
                    fontsize=fontsizes_lq_plots["legend"],
                    ncol=2,
                )

                self.main.plot.fig.gca().add_artist(legend_shp)

        else:
            if length <= 20:
                self.main.plot.fig.legend(
                    handles=legend_handles,
                    title=legend_title,
                    title_fontsize=fontsizes_lq_plots["legend"],
                    alignment="left",
                    bbox_to_anchor=(0.88, 0.88),
                    loc="upper left",
                    frameon=False,
                    fontsize=fontsizes_lq_plots["legend"],
                )
            else:
                self.main.plot.fig.legend(
                    handles=legend_handles,
                    title=legend_title,
                    title_fontsize=fontsizes_lq_plots["legend"],
                    alignment="left",
                    bbox_to_anchor=(0.88, 0.88),
                    loc="upper left",
                    frameon=False,
                    fontsize=fontsizes_lq_plots["legend"],
                    ncol=2,
                )

            legend_aoi = self.main.plot.fig.legend(
                handles=self.handles_aoi,
                title=translations[language]["map"]["aoi"],
                title_fontsize=fontsizes_lq_plots["legend"],
                bbox_to_anchor=(0.88, 1),
                alignment="left",
                loc="upper left",
                frameon=False,
                fontsize=fontsizes_lq_plots["legend"],
            )
            self.main.plot.fig.gca().add_artist(legend_aoi)

    def plot_shp(
        self,
        shp: gpd.GeoDataFrame,
        order_list: Optional[List[str]] = None,
    ) -> None:

        lw = 0

        if order_list == None:
            order_list = self.main.ls.valid_ac

        for ac in order_list:  # type: ignore
            if ac in [*shp["AREA_CODE"]]:
                row_color = self.main.ls.cc_dict[ac]  # type: ignore
                row_shp = shp.loc[shp["AREA_CODE"] == ac]
                if type(row_color) == float:
                    if math.isnan(row_color):
                        row_color = "black"
                        warnings.warn(
                            f"Warning: Row color for {ac} in excel-sheet is empty! Color set to black.\n"
                        )
                row_shp.plot(
                    color=row_color, ax=self.main.plot.ax, lw=lw, zorder=1, alpha=0.9
                )
                handle = mpl.patches.Patch(  # type: ignore
                    color=row_color,
                    lw=1,
                    fill=True,
                    label=textwrap.fill(self.main.ls.ac_names_dict[ac], width=25),
                )
                self.main.plot.handles.append(handle)

    def set_title(
        self,
        LQ: Optional[str] = None,
        LS: Optional[str] = None,
        AC: Optional[str] = None,
        ac_list: Optional[List[str]] = None,
    ):
        translation_vars = {"region": self.main.region}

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
                    LQ_Text = self.main.ls.lq_names_dict[LQ]
                    translation_vars["LQ_Text"] = LQ_Text
            if LS != None:
                title_name = "title_ls"
                LS_Text = self.main.ls.ls_names_dict[LS]
                translation_vars["LS_Text"] = LS_Text
            if AC != None:
                title_name = "title_shp"
                AC_Text = self.main.ls.ac_names_dict[int(AC)]  # type: ignore
                translation_vars["AC_Text"] = AC_Text

            # Generate title
            title = textwrap.fill(
                translate(
                    translations, "de", label_title, title_name, **translation_vars
                ),  # type: ignore
                width=45,
            )

        self.main.plot.ax.set_title(
            title, loc="center", size=fontsizes_lq_plots["title"], pad=30
        )

    def save_fig(self, save_fn):
        check_existing_directory(save_fn)
        plt.savefig(save_fn, dpi=dpi, bbox_inches="tight")

    def plot(
        self,
        shp: Optional[gpd.GeoDataFrame] = None,
        LQ: Optional[str] = None,
        LS: Optional[str] = None,
        AC: Optional[str] = None,
        ac_list: Optional[List[str]] = None,
        LQ_check: bool = False,
        save: bool = False,
        save_fn: Optional[Path] = None,
    ):
        """Create a comprehensive landscape quality map with multiple visual layers.

        Generates a complete cartographic visualization combining landscape category data,
        area of interest boundaries, excluded zones, city markers, legends, north arrow,
        scalebar, and a Germany overview inset map. This method orchestrates multiple
        plotting components to produce publication-ready maps showing renewable energy
        siting suitability or landscape quality assessments. The map includes proper
        cartographic elements positioned to avoid overlap, with customizable legend layouts
        depending on the number of categories. Execution time is tracked and reported for
        performance monitoring.

        Parameters
        ----------
        shp : Optional[gpd.GeoDataFrame], optional
            GeoDataFrame containing the landscape category polygons to visualize. Must
            include an "AREA_CODE" column for category identification and color mapping.
            If None, no category layers will be plotted. By default None.
        LQ : Optional[str], optional
            Landscape Quality category identifier for title generation. Used to create
            descriptive plot titles from translation dictionaries. Should be a valid key
            in self.main.ls.lq_names_dict or "LQ" for generic title. By default None.
        LS : Optional[str], optional
            Landscape Structure category identifier for title generation. Used to create
            descriptive plot titles from translation dictionaries. Should be a valid key
            in self.main.ls.ls_names_dict. By default None.
        AC : Optional[str], optional
            Area Code category identifier for title generation. Used to create descriptive
            plot titles from translation dictionaries. Should be a valid key in
            self.main.ls.ac_names_dict. By default None.
        ac_list : Optional[List[str]], optional
            List of area codes to plot in specific order. If provided, overrides default
            ordering and simplifies the title to just the region name. By default None.
        LQ_check : bool, optional
            Controls legend layout mode. If True, uses specialized layout for Landscape
            Quality maps with potentially many categories (supports up to 2-column legends).
            If False, uses standard layout for fewer categories. By default False.
        save : bool, optional
            If True, saves the figure to disk at the path specified by save_fn. If False,
            only displays the plot without saving. By default False.
        save_fn : Optional[Path], optional
            File path where the figure should be saved when save=True. Should include
            appropriate extension (.png, .pdf, etc.). If save=True but save_fn=None, the
            figure will not be saved. By default None.
        """
        self.main.plot.handles = (
            []
        )  # Reset handles at the start of each plot (otherwise the legend handles pile up for consecutive plot calls)
        self.handles_aoi = []
        start_time = time.perf_counter()

        # Plot layout with general maps

        self.main.plot._subplot()

        self.plot_shp(shp=shp)  # type: ignore
        self.set_title(LQ=LQ, LS=LS, AC=AC, ac_list=ac_list)

        # plot excluded areas and aoi shapefile
        self.plot_aoi()
        # plot the excluded areas (built up areas, water bodies, relief)
        self.plot_exc()
        # plot capital cities of counties
        self.main.plot._plot_cities()
        # add legend
        self.add_legend(LQ=LQ_check)
        # remove ticks and labels of map
        self.main.plot._xy_labels_ticks()
        if self.position_inset_map == self.position_north_arrow:
            print(
                f"The positions for north arrow and inset map are the same: {self.position_inset_map}"
            )
            self.change_position()
        # add north arrow as image
        self.north_arrow()
        # add scalebar
        self.main.plot._scalebar()
        # add crs annotation as text

        # add inset map with germany overview
        self.inset_map()

        # remove spines from map layout
        self.main.plot.ax.spines[:].set_visible(False)

        if save:
            if save_fn != None:
                self.save_fig(save_fn)

        plt.show()

        end_time = time.perf_counter()
        print(f"plot completed in {end_time - start_time:0.2f} seconds")

    def plotting_general(
        self,
        LQ: Optional[List[str]] = None,
        LS: Optional[List[str]] = None,
        AC: Optional[List[Union[str, int]]] = None,
        direction: Optional[str] = None,
        all: bool = False,
        save: bool = False,
    ):
        """Generate multiple landscape quality maps in batch based on category selection.

        Orchestrates batch map generation by building a category selection using the
        hierarchical selection logic, loading the full landscape dataset, and iterating
        through each selected category to create individual maps. This method filters the
        complete shapefile by category identifiers (LQ_TEXT, LS_TEXT, or AREA_CODE) and
        produces separate publication-ready maps for each selection. Useful for generating
        comprehensive map sets for reports, presentations, or documentation where multiple
        landscape categories need visualization. Each map is saved to a category-specific
        output path determined by the path configuration.

        Parameters
        ----------
        LQ : Optional[List[str]], optional
            List of Landscape Quality category identifiers to plot. Must be valid values
            from self.main.ls.valid_lq. Each category will be filtered from the full
            shapefile and plotted separately. If None, no LQ-level plots are generated.
            By default None.
        LS : Optional[List[str]], optional
            List of Landscape Structure category identifiers to plot. Must be valid values
            from self.main.ls.valid_ls. Each category will be filtered from the full
            shapefile and plotted separately. If None, no LS-level plots are generated.
            By default None.
        AC : Optional[List[Union[str, int]]], optional
            List of Area Code category identifiers to plot (accepts strings or integers).
            Must be valid values from self.main.ls.valid_ac. Each category will be filtered
            from the full shapefile and plotted separately. If None, no AC-level plots are
            generated. By default None.
        direction : Optional[str], optional
            Hierarchical selection direction passed to self.selection(). "up" expands to
            parent categories, "down" expands to child categories, "none" selects only
            specified categories. If None, defaults to "none" (no expansion). By default None.
        all : bool, optional
            If True, generates maps for all categories at all hierarchical levels (LQ, LS,
            AC), ignoring other category parameters and direction. By default False.
        save : bool, optional
            If True, saves each generated map to disk at paths determined by
            self.main.paths.lq_landscape_map_out(), ls_landscape_map_out(), or
            ac_landscape_map_out(). If False, only displays maps without saving.
            By default False.
        """
        # General shapefile plot
        print("Checking selection.")

        # If no direction has been selected, set it to none
        if direction == None:
            direction = "none"

        lq_list, ls_list, ac_list = self.selection(
            direction=direction, LQ=LQ, LS=LS, AC=AC, all=all  # type: ignore
        )
        print(f"lq_list = {lq_list}\nls_list = {ls_list}\nac_list = {ac_list}\n")
        shp = gpd.read_file(self.main.paths.lq_full_out())
        print("\n------------------------------\n\nStart plotting")
        if lq_list != None:
            for i in lq_list:
                if i == "LQ":
                    print("Plotting LQ\n")
                    save_fn = self.main.paths.lq_landscape_map_out(i)
                    self.plot(
                        shp=shp,
                        LQ=i,
                        LQ_check=True,
                        save=save,
                        save_fn=save_fn,
                    )
                else:
                    print(f"Plotting LQ: {i}\n")
                    save_fn = self.main.paths.lq_landscape_map_out(i)
                    temp_shp = shp.loc[shp["LQ_TEXT"] == i]
                    self.plot(
                        shp=temp_shp,
                        LQ=i,
                        LQ_check=True,
                        save=save,
                        save_fn=save_fn,
                    )
        if ls_list != None:
            for i in ls_list:
                print(f"Plotting LS: {i}")
                save_fn = self.main.paths.ls_landscape_map_out(i)
                temp_shp = shp.loc[shp["LS_TEXT"] == i]
                self.plot(
                    shp=temp_shp,
                    LS=i,
                    save=save,
                    save_fn=save_fn,
                )
        if ac_list != None:
            ac_list = [int(i) for i in ac_list]
            for i in ac_list:
                print(f"Plotting AREA_CODE: {i}")
                save_fn = self.main.paths.ac_landscape_map_out(str(i))

                temp_shp = shp.loc[shp["AREA_CODE"] == i]
                self.plot(
                    shp=temp_shp,
                    AC=i,  # type: ignore
                    save=save,
                    save_fn=save_fn,
                )

    # Plotting-function for GUI
    @pipeline_step(output=None, deps=["ls.create_full_lq"])
    def start_plotting(
        self,
        LQ: Optional[List[str]] = None,
        LS: Optional[List[str]] = None,
        AC: Optional[List[int]] = None,
        direction: Optional[str] = None,
        all: bool = False,
        save: bool = False,
    ) -> None:
        """Pipeline entry point for batch landscape quality map generation with user interaction.

        Serves as the pipeline-registered wrapper for landscape map generation, providing
        interactive user prompting for save confirmation before delegating to plotting_general()
        for batch map creation. This method is designed to be called by the pipeline orchestrator
        or GUI, ensuring the full LQ shapefile is created before plotting begins (via pipeline
        dependency on "ls.create_full_lq"). After successful completion, prints a completion
        message to indicate the batch plotting workflow has finished. The interactive save
        prompt allows users to confirm their intention before generating potentially many maps.

        Parameters
        ----------
        LQ : Optional[List[str]], optional
            List of Landscape Quality category identifiers to plot. Passed directly to
            plotting_general(). Must be valid values from self.main.ls.valid_lq. By default None.
        LS : Optional[List[str]], optional
            List of Landscape Structure category identifiers to plot. Passed directly to
            plotting_general(). Must be valid values from self.main.ls.valid_ls. By default None.
        AC : Optional[List[int]], optional
            List of Area Code category identifiers to plot. Passed directly to
            plotting_general(). Must be valid values from self.main.ls.valid_ac. By default None.
        direction : Optional[str], optional
            Hierarchical selection direction ("up", "down", or "none"). Passed directly to
            plotting_general() for category expansion logic. By default None.
        all : bool, optional
            If True, generates maps for all categories at all hierarchical levels. Passed
            directly to plotting_general(). By default False.
        save : bool, optional
            Controls whether to save generated maps to disk. If None, prompts user
            interactively with "Do you want to save the plots? (y/n)". If explicitly set
            to True or False, uses that value without prompting. By default False.

        Notes
        -----
        Pipeline integration:
        - Decorated with @pipeline_step to register with the pipeline orchestrator
        - Dependency on "ls.create_full_lq" ensures full landscape shapefile exists
        - Output=None indicates this is an end node in the pipeline (generates files as
          side effects rather than returning data for downstream steps)

        Interactive behavior:
        - If save parameter is None, launches interactive prompt asking user to confirm
          save intention with yes/no input
        - Converts user response ("y"/"n") to boolean before passing to plotting_general()

        Workflow:
        1. Checks if save is None and prompts user if needed
        2. Calls plotting_general() with all parameters to perform batch map generation
        3. Prints completion message with visual separator line

        This method acts as a thin wrapper providing pipeline integration and user
        interaction around the core plotting_general() functionality.
        """

        # Plotting shapefiles
        if save == None:
            save_str = check_input(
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
        self.plotting_general(
            LQ=LQ,
            LS=LS,
            AC=AC,  # type: ignore
            direction=direction,
            all=all,
            save=save,
        )

        print(
            "\n\nPlotting complete."
            + "\n-----------------------------------------------------------------\n\n"
        )
