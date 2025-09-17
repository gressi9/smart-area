# code_complete.py

from collections import Counter, defaultdict
import glob
import re
import string
import time
from typing import Any, Dict, List, Literal, Optional, Set, Tuple, Union

import matplotlib as mpl
from matplotlib import pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
from matplotlib_scalebar.scalebar import ScaleBar
from matplotlib import rcParams
import matplotlib.image as img
import matplotlib.patheffects as path_effects
import matplotlib.lines as mlines
import pandas as pd
import numpy as np
import geopandas as gpd
import seaborn as sns
import scipy.cluster.hierarchy as shc
import rasterio as rio

from sklearn.cluster import AgglomerativeClustering
from sklearn.decomposition import PCA
from sklearn.impute import KNNImputer
from textwrap import wrap
from rasterio.plot import plotting_extent
from mpl_toolkits.axes_grid1.inset_locator import inset_axes

# custom data imports
from config import (
    filepaths_ingo,
    outpaths_ingo,
    filepaths_lauspree,
    outpaths_lauspree,
    energy,
)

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
    fontsizes_map,
)

from translations import translations, translations_columns

from surveydata_dicts import (
    attributes_dict,
    energy_transition_dict,
    energy_sources_dict,
    energy_transition_statements_dict,
    expansion_dict,
    law_dict,
    siting_dict,
    siting_statements_dict,
    landscapes_dict,
    pairwise_dict,
    codes_dict,
    landscapes_cluster_labels_dict_codes,
    gis_dict,
    renewables_dict,
    renewables_expansion_dict,
    slices,
    wind_order_questions_ls,
    pv_order_questions_ls,
    order_questions_ls,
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

# custom class imports
from negotiation_utils import NegotiationUtils
from statistics_utils import StatisticsUtils

from helper import Helper

sns.set_style("whitegrid", {"axes.grid": True})


class CodeComplete(Helper):

    def __init__(
        self,
        filepaths: Dict[str, str],
        region: str,
        short: str,
        crs: str,
        crs_name: str,
        outpaths: Dict[str, str],
    ):
        super().__init__()
        self.filepaths = filepaths  # Filepaths for the region
        self.region = region  # Full name of the region
        self.short = short  # Short name for the region
        self.crs = crs  # Coordinate Reference System
        self.crs_name = crs_name  # Name of the Coordinate Reference System
        self.outpaths = outpaths  # Output filepaths for the region

        # custom class functions
        self.negotiation_utils = NegotiationUtils(self)
        self.statistics_utils = StatisticsUtils(self)

        # Load the data once in the constructor
        self.lq_df = self.read_xlsx()
        self.fill_columns()  # fills empty rows with the previous row's values

        self.df_survey = self.read_csv()

        # Initialize valid inputs for survey data
        self.valid_categories = self.df_survey["category"].unique()
        self.valid_fields = self.df_survey["field"].unique()
        self.valid_ids = self.df_survey.index.get_level_values(0).unique().tolist()
        self.valid_clusters = np.unique(self.clustering()).tolist()

        # Initialize lists for valid inputs of landscape data
        self.valid_ls = self.lq_df["LS_TEXT"].unique()
        self.valid_lq = self.lq_df["LQ_TEXT"].unique()
        self.valid_ac = self.lq_df["AREA_CODE"].unique()

        self.valid_ls_survey = [
            x for x in self.valid_ls if x not in ["MIL", "TEX"]
        ]  # list where 'MIL' and 'TEX' are removed for the survey data

        self.valid_columns: List[str] = [
            k for k in self.attributes_dict.values() if "ID" not in k
        ]

        # Initialize dicts once
        self.cc_dict = self.get_color_codes()
        self.lq_names_dict = self.create_lq_names_dict()
        self.ls_names_dict = self.create_ls_names_dict()
        self.ac_names_dict = self.create_ac_names_dict()

        # Initialize shape files list once
        self.shapes_list: List[str] = glob.glob(
            self.filepaths["shapes"]
        )  # change directory if necessary

        # Create the LQ dictionary once
        self.lq_dict = self.create_lq_dict()

        self.area_codes_restriction = self.get_area_codes_restriction()
        self.key_list_restrictions = [
            *self.area_codes_restriction[self.energy[0]].keys()
        ]

        self.valid_levels = ["base", "dissolved", "overlay", "full"]
        self.valid_restrictions_plot = ["exc", "res", "free", "merged"]

    ### CLASS VARIABLES ###
    energy = energy

    ## PLOTTING ##
    dpi = dpi
    color_wind = color_wind
    color_pv = color_pv

    cmap_raster = cmap_raster
    cmap_shape = cmap_shape
    category_colors = category_colors

    fp_north_arrow = fp_north_arrow
    fp_shape_ger = fp_shape_ger

    @property
    def samplesize(self) -> int:
        """Returns the number of rows in the survey DataFrame."""
        return len(self.df_survey) if self.df_survey is not None else 0

    ## FONTSIZES ##
    fontsizes_cluster = fontsizes_cluster
    fontsizes_map = fontsizes_map

    ## TRANSLATION ##
    translations = translations
    translations_columns = translations_columns

    ## SURVEYDATA DICTS ##

    attributes_dict = attributes_dict
    energy_transition_dict = energy_transition_dict
    energy_sources_dict = energy_sources_dict
    energy_transition_statements_dict = energy_transition_statements_dict
    expansion_dict = expansion_dict
    law_dict = law_dict
    siting_dict = siting_dict
    siting_statements_dict = siting_statements_dict
    landscapes_dict = landscapes_dict
    pairwise_dict = pairwise_dict
    codes_dict = codes_dict
    landscapes_cluster_labels_dict_codes = landscapes_cluster_labels_dict_codes
    gis_dict = gis_dict
    renewables_dict = renewables_dict
    renewables_expansion_dict = renewables_expansion_dict
    slices = slices
    wind_order_questions_ls = wind_order_questions_ls
    pv_order_questions_ls = pv_order_questions_ls
    order_questions_ls = order_questions_ls

    ### STATISTICAL ANALYSIS ###

    ## CLUSTER ##

    valid_linkage_methods: Set[str] = {
        "single",
        "complete",
        "average",
        "centroid",
        "median",
        "ward",
        "weighted",
    }

    #####METHODS#####

    ###LQ###

    def read_xlsx(self) -> pd.DataFrame:
        df = pd.read_excel(self.filepaths["lq_table"], header=0, usecols="A:P")
        return df

    def fill_columns(
        self,
        mindex: bool = False,
        printer: bool = False,
    ) -> None:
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
        self,
        printer: bool = False,
    ) -> Dict[str, Dict[str, List[int]]]:
        area_code_columns = [
            x for x in self.lq_df.columns if x.startswith(tuple(self.energy))
        ]

        area_codes = {
            e: {
                col.split("_")[-1]: self.lq_df[self.lq_df[col].notnull()]["AREA_CODE"]
                .unique()
                .tolist()
                for col in area_code_columns
                if e in col
            }
            for e in self.energy
        }

        if printer:
            print(f"Area codes for region {self.region}:\n\n{area_codes}\n")

        return area_codes

    def create_lq_names_dict(
        self,
        printer: bool = False,
    ) -> Dict[str, str]:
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

    def create_ls_names_dict(
        self,
        printer: bool = False,
    ) -> Dict[str, str]:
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

    def create_ac_names_dict(
        self,
        printer: bool = False,
    ) -> Dict[str, str]:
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
        self,
        printer: bool = False,
    ) -> Dict[str, Dict[str, Dict[int, str]]]:
        lq_list = self.lq_df["LQ_TEXT"].unique().tolist()
        ls_list = self.lq_df["LS_TEXT"].unique().tolist()
        area_codes = self.lq_df["AREA_CODE"].unique().tolist()
        color_codes_list = self.lq_df["COLOR_CODE"].astype(str).tolist()

        color_dict = {
            lq: {
                ls: {
                    ac: cc
                    for ac in area_codes
                    if ac
                    in self.lq_df.loc[self.lq_df["LS_TEXT"] == ls, "AREA_CODE"]
                    .unique()
                    .tolist()
                    for cc in color_codes_list
                    if cc
                    in self.lq_df.loc[
                        self.lq_df["AREA_CODE"] == ac, "COLOR_CODE"
                    ].tolist()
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
            print(
                f"Extracted color codes from Table for region {self.region}: \n{color_dict}\n"
            )

        return color_dict

    def create_lq_dict(
        self,
        printer: bool = False,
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

    def create_ls(
        self,
        shapes_to_create: Optional[List[str]] = None,
        save: bool = True,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        if shapes_to_create and not set(shapes_to_create).issubset(self.valid_ls):
            invalid_shapes = [
                shape for shape in shapes_to_create if shape not in self.valid_ls
            ]
            raise ValueError(
                f"Invalid shape(s): {', '.join(invalid_shapes)}. Valid shapes are: {', '.join(self.valid_ls)}."
            )

        for ls_dict in self.lq_dict.values():
            # If `shapes_to_create` is None, process all shapes
            # Otherwise, process only the shapes in `shapes_to_create`
            for ls, shape_dict in ls_dict.items():
                if shapes_to_create and ls not in shapes_to_create:
                    continue
                save_fn = f"{self.outpaths['ls']}{ls}.shp"
                title = f"{ls} in {self.region}"
                if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                    shp = gpd.read_file(save_fn)
                    if plotter:
                        self.quick_plot("shape", shp, title)
                    continue

                print(f"Creating file {save_fn.split('/')[-1]}...")
                start_time = time.perf_counter()
                shp = gpd.pd.concat(
                    [
                        gpd.read_file(filepath).to_crs(self.crs)
                        for filepath in shape_dict.values()
                    ]
                )
                shp = gpd.GeoDataFrame(
                    shp, geometry="geometry", crs=self.crs
                )  # Ensure GeoDataFrame
                shp = shp.drop(columns=["Shape_Area", "Shape_Leng"])
                if plotter:
                    self.quick_plot("shape", shp, title)
                if save:
                    check_existing_directory(self.outpaths["ls"])
                    shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")
                print(
                    f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
                )

    def create_lq(
        self,
        shapes_to_create: Optional[List[str]] = None,
        save: bool = True,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        if shapes_to_create and not set(shapes_to_create).issubset(self.valid_lq):
            invalid_shapes = [
                shape for shape in shapes_to_create if shape not in self.valid_lq
            ]
            raise ValueError(
                f"Invalid shape(s): {', '.join(invalid_shapes)}. Valid shapes are: {', '.join(self.valid_lq)}."
            )

        for lq, ls_dict in self.lq_dict.items():
            # If `shapes_to_create` is None, process all shapes
            # Otherwise, process only the shapes in `shapes_to_create`
            if shapes_to_create and lq not in shapes_to_create:
                continue
            save_fn = f"{self.outpaths['lq']}{lq}.shp"
            title = f"{lq} in {self.region}"
            if not overwrite_check(
                save_fn,
                silent,
                overwrite,
                overwrite_all,
            ):
                shp = gpd.read_file(save_fn)
                if plotter:
                    self.quick_plot("shape", shp, title)
                continue

            print(f"Creating file {save_fn.split('/')[-1]}...")
            start_time = time.perf_counter()
            shp = gpd.pd.concat(
                [
                    gpd.read_file(filepath).to_crs(self.crs)
                    for shape_dict in ls_dict.values()
                    for filepath in shape_dict.values()
                ]
            )
            shp = gpd.GeoDataFrame(
                shp, geometry="geometry", crs=self.crs
            )  # Ensure GeoDataFrame
            shp = shp.drop(columns=["Shape_Area", "Shape_Leng"])
            if plotter:
                self.quick_plot("shape", shp, title)
            if save:
                check_existing_directory(self.outpaths["lq"])
                shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")
            print(
                f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
            )

    def create_full_lq(
        self,
        save: bool = True,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> gpd.GeoDataFrame:
        save_fn = f"{self.outpaths['full']}LQ.shp"
        title = f"LQ for {self.region}"
        if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
            shp = gpd.read_file(save_fn)
            if plotter:
                self.quick_plot("shape", shp, title)
            return shp

        print(f"Creating file {save_fn.split('/')[-1]}...")
        start_time = time.perf_counter()
        shp = gpd.pd.concat(
            [
                gpd.read_file(filepath).to_crs(self.crs)
                for ls_dict in self.lq_dict.values()
                for shape_dict in ls_dict.values()
                for filepath in shape_dict.values()
                if "EXC" not in filepath
            ]
        )
        shp = gpd.GeoDataFrame(
            shp, geometry="geometry", crs=self.crs
        )  # Ensure GeoDataFrame
        shp = shp.drop(columns=["Shape_Area", "Shape_Leng"])
        if plotter:
            self.quick_plot("shape", shp, title)
        if save:
            check_existing_directory(self.outpaths["full"])
            shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")
        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )
        return shp

    def create_all(
        self,
        save: bool = True,
        plotter: bool = False,
        silent: bool = True,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        start_time = time.perf_counter()
        self.create_ls(
            shapes_to_create=None,
            save=save,
            plotter=plotter,
            silent=silent,
            overwrite=overwrite,
            overwrite_all=overwrite_all,
        )
        self.create_lq(
            shapes_to_create=None,
            save=save,
            plotter=plotter,
            silent=silent,
            overwrite=overwrite,
            overwrite_all=overwrite_all,
        )
        self.create_full_lq(
            save=save,
            plotter=plotter,
            silent=silent,
            overwrite=overwrite,
            overwrite_all=overwrite_all,
        )
        end_time = time.perf_counter()
        print(f"{self.short} completed in: {end_time - start_time:0.2f}s")

    ###DATA ANALYSIS###

    def read_csv(self) -> pd.DataFrame:
        """Reads the CSV file and processes it into a DataFrame."""
        df = pd.read_csv(
            filepath_or_buffer=self.filepaths["csv"], sep=",", header=0, index_col=0
        )
        df.rename(columns=self.attributes_dict, inplace=True)
        df.index.name = "ID"
        return df

    def get_count(
        self,
        column: str,
        index_column: Optional[str] = None,
        printer: bool = False,
    ) -> Optional[pd.Series]:
        """Returns the value counts for a specified column."""
        if column not in self.valid_columns:
            raise ValueError(
                f"Invalid value for column: {column}.\n\nExpected one of {self.valid_columns}"
            )

        if index_column is not None and index_column not in self.valid_columns:
            raise ValueError(
                f"Invalid value for index_column: {index_column}.\n\nExpected one of {self.valid_columns}"
            )
        if self.df_survey is not None:
            if index_column:
                count = self.df_survey.groupby(index_column)[column].value_counts()
            else:
                count = self.df_survey[column].value_counts()
            if printer:
                print(
                    f"Value count for column '{column}' in region {self.region}:\n{count}"
                )
            return count
        return None

    def slice_data(
        self,
        slice_name: str,
        printer: bool = False,
    ) -> pd.Series:
        """Returns a sliced DataFrame based on the provided slice name."""
        if slice_name not in self.slices:
            raise ValueError(
                f"Invalid value for slice_name: {slice_name}.\n\nExpected one of {list(self.slices.keys())}"
            )
        df_sliced = self.df_survey.iloc[:, self.slices[slice_name].tolist()].copy()
        if printer:
            print(
                f"Sliced dataframe for slice '{slice_name}' in region {self.region}:\n{df_sliced}\n"
            )
        return df_sliced

    def melt_data(
        self,
        slice_name: str,
        printer: bool = False,
    ) -> pd.DataFrame:
        """Melts the data for the specified slice name."""
        df_survey_sliced = self.slice_data(slice_name)
        df_melted = pd.melt(
            df_survey_sliced.reset_index(),
            id_vars=[*self.attributes_dict.values()],
            var_name=slice_name,
            value_name="values",
        )
        df_melted["energy"] = np.where(
            df_melted[slice_name].str.contains("W"),
            "wind",
            np.where(df_melted[slice_name].str.contains("PV"), "pv", ""),
        )
        df_melted[slice_name] = df_melted[slice_name].map(
            getattr(self, slice_name + "_dict")
        )
        if printer:
            print(
                f"Melted dataframe for slice '{slice_name}' in region {self.region}:\n{df_melted}\n"
            )
        return df_melted

    def melt_drop_na(
        self,
        slice_name: str,
    ) -> pd.DataFrame:
        """Melts the data and drops rows with NA values."""
        df_melted = self.melt_data(slice_name)
        return df_melted.dropna(subset=["values"])

    def get_clean_data_landscapes(
        self,
        type: str,
    ) -> Union[pd.DataFrame, pd.Series]:
        if type == "wide":
            return self.slice_data("landscapes").drop(
                columns=[
                    k for k in list(self.attributes_dict.values()) if "ID" not in k
                ]
            )
        elif type == "long":
            df = self.melt_data("landscapes").drop(
                columns=[
                    k for k in list(self.attributes_dict.values()) if "ID" not in k
                ]
            )
            df["landscapes"] = df["landscapes"].replace(self.gis_dict)
            df["region"] = self.region
            return df
        else:
            # Return an empty DataFrame if type is not recognized
            return pd.DataFrame()

    def subset_id(
        self,
        column: str,
        printer: bool = False,
    ) -> Dict[Any, List[Any]]:
        """Returns a dictionary of IDs for each value in a specified column."""
        if column not in self.valid_columns:
            raise ValueError(
                f"Invalid value for column: {column}.\n\nExpected one of {self.valid_columns}"
            )

        # Group by the specified column
        grouped = self.df_survey.groupby(column)

        # Create the subset_id_dict by using a dictionary comprehension
        subset_id_dict = {
            group_name: df.index.get_level_values("ID").unique().astype(str).tolist()
            for group_name, df in grouped
        }
        if printer:
            print(
                f"ID dictionary for column '{column}' in region {self.region}:\n{subset_id_dict}\n"
            )
        return subset_id_dict

    def subset_data_by_value(
        self,
        column: str,
        subset_value: str,
        slice_name: str,
        printer: bool = False,
    ) -> Tuple[pd.DataFrame, List[str]]:
        """Returns a subset of data for a specific column and value, and a list of IDs."""
        if column not in self.valid_columns:
            raise ValueError(
                f"Invalid value for column: {column}.\n\nExpected one of {self.valid_columns}"
            )
        valid_subset_values = self.df_survey[column].unique()
        if subset_value not in valid_subset_values:
            raise ValueError(
                f"Invalid value for subset_value: {subset_value}.\n\nExpected one of {valid_subset_values}"
            )

        df_melted = self.melt_data(slice_name)
        df_subset = df_melted[df_melted[column] == subset_value]
        subset_id_list = df_subset["ID"].astype(str).unique().tolist()

        if printer:
            print(
                f"Dataframe for {subset_value} in column '{column}' for region {self.region}:\n{df_subset}\n"
            )
            print(
                f"ID list for {subset_value} in column '{column}': {subset_id_list}\n"
            )
        return df_subset, subset_id_list

    def get_mean_per_landscape_and_energy(
        self,
        group_by: str,
        printer: bool = False,
        save: bool = False,
    ) -> Optional[pd.DataFrame]:
        """Returns the mean value per landscape and energy grouped by the specified column."""
        if group_by not in ["field", "category"]:
            raise ValueError(
                f"Invalid value for group_by: {group_by}.\n\nExpected 'field' or 'category'"
            )

        df = self.melt_data("landscapes")
        # Group by the specified column, landscape, and energy, then calculate the mean
        mean_values = (
            df.groupby([group_by, "landscapes", "energy"])["values"]
            .mean()
            .reset_index()
        )

        if printer:
            print(
                f"Mean values per landscape and energy grouped by '{group_by}' in region {self.region}:\n{mean_values}"
            )
        if save:
            mean_values.to_excel(
                f"{self.outpaths['excel']}{self.short}_mean_values_landscape_energy.xlsx"
            )

        return mean_values

    ###CLUSTER###

    def fill_missing_values(
        self,
        slice_name: str = "landscapes",
    ) -> np.ndarray:
        df_sliced = self.slice_data(slice_name)

        # only use numeric columns in input df
        X = df_sliced._get_numeric_data()

        # filling in missing values using the k-Nearest Neighbors approach
        imputer = KNNImputer(n_neighbors=2, weights="distance")

        return imputer.fit_transform(X)

    def pca_analysis(
        self,
        slice_name: str = "landscapes",
    ) -> np.ndarray:
        X = self.fill_missing_values(slice_name)
        pca = PCA(n_components=2, random_state=2)
        X_pca = pca.fit_transform(X)

        print(
            "Explained Variance Ratio: "
            + str(pca.explained_variance_ratio_.cumsum()[1])
        )
        return X_pca

    def dendrogram(
        self,
        slice_name: str = "landscapes",
        linkage: str = "ward",
    ) -> None:
        X = self.fill_missing_values(slice_name)

        if linkage not in self.valid_linkage_methods:
            raise ValueError(
                f"Invalid value for linkage: {linkage}.\n\n Expected one of {self.valid_linkage_methods}"
            )

        # plot dendrogram for best number of clusters
        fig, ax = plt.subplots(figsize=(6, 4))
        shc.dendrogram(shc.linkage(X, method=linkage), ax=ax)
        ax.set_title(
            f"Cluster dendrogram using {linkage} linkage for {self.region}", pad=15
        )
        ax.set_ylabel("Euclidean distance", labelpad=10)

        # Remove x-axis tick labels
        ax.tick_params(bottom=False, left=True, labelbottom=False)
        ax.spines[["top", "bottom", "left", "right"]].set_visible(False)

        plt.show()

    def clustering(
        self,
        slice_name: str = "landscapes",
        linkage: str = "ward",
        threshold: int = 600,
        printer: bool = False,
    ) -> List[int]:
        X = self.fill_missing_values(slice_name)

        if linkage not in self.valid_linkage_methods:
            raise ValueError(
                f"Invalid value for linkage: {linkage}.\n\n Expected one of {self.valid_linkage_methods}"
            )

        # fit model with best number of k from dendrogram
        cluster = AgglomerativeClustering(
            n_clusters=None,
            metric="euclidean",
            linkage=linkage,
            distance_threshold=threshold,
        )  # adjust threshold based on the dendrogram plot
        cluster_model = cluster.fit_predict(X)
        cluster_labels = cluster_model.tolist()
        # swap list values for Lausitz-Spreewald so that order of cluster label values from 0 to 1 is correct
        if (
            self.short == "lauspree" and len(Counter(cluster_labels).keys()) <= 2
        ):  # only swap if number of clusters is <= 2
            cluster_labels = [1 if x == 0 else 0 for x in cluster_labels]

        if printer:
            print(
                f"Cluster labels for region {self.region}:\n{Counter(cluster_labels)}\n"
            )

        return cluster_labels

    def assign_clustering_to_df(
        self,
        slice_name: str = "landscapes",
        linkage: str = "ward",
        printer: bool = False,
    ) -> pd.DataFrame:
        cluster_labels = self.clustering(slice_name, linkage)
        df_sliced_cluster = self.slice_data(slice_name)
        df_sliced_cluster = df_sliced_cluster.set_index(
            pd.Index(cluster_labels, name="cluster"), append=True
        )
        if printer:
            print(
                f"Number of clusters for region {self.region} = {1+np.amax(cluster_labels)}\n"
            )
            print(
                f"AgglomerativeClustering w/ {linkage} result for region {self.region}:\n{Counter(cluster_labels)}\n"
            )
            print(
                f"Updated dataframe with Cluster IDs for region {self.region}:\n{df_sliced_cluster}\n"
            )
        return df_sliced_cluster

    def reshape_cluster_to_long(self):
        df = self.assign_clustering_to_df()

        # Reset index to make Cluster a column
        df_reset = df.reset_index()

        # Identify wind and PV columns
        wind_cols = [col for col in df.columns if col.startswith("W")]
        pv_cols = [col for col in df.columns if col.startswith("PV")]

        # Melt wind columns
        wind_long = pd.melt(
            df_reset,
            id_vars=["ID", "cluster"],
            value_vars=wind_cols,
            var_name="landscapes",
            value_name="values",
        )
        wind_long["energy"] = "wind"

        # Melt PV columns
        pv_long = pd.melt(
            df_reset,
            id_vars=["ID", "cluster"],
            value_vars=pv_cols,
            var_name="landscapes",
            value_name="values",
        )
        pv_long["energy"] = "pv"

        # Combine both dataframes
        df_long = pd.concat([wind_long, pv_long], ignore_index=True)

        # Rename landscape names
        df_long["landscapes"] = df_long["landscapes"].map(self.codes_dict)

        # Sort values
        df_long = df_long.sort_values(["landscapes", "energy"]).reset_index(drop=True)

        return df_long

    def get_cluster_ids(
        self,
        slice_name: str = "landscapes",
        linkage: str = "ward",
        printer: bool = False,
    ) -> Dict[int, str]:
        df_sliced_cluster = self.assign_clustering_to_df(slice_name, linkage)
        grouped_cluster = df_sliced_cluster.groupby(level=1)
        cluster_id_dict = {
            str(cluster_label): df.index.get_level_values(0).astype(str).tolist()
            for cluster_label, df in grouped_cluster
        }
        if printer:
            print(
                f"Cluster ID dictionary for region {self.region}:\n\n{cluster_id_dict}"
            )
        return cluster_id_dict

    def cluster_means(
        self,
        slice_name: str = "landscapes",
        linkage: str = "ward",
        printer: bool = False,
    ) -> None:
        df_sliced_cluster = self.assign_clustering_to_df(slice_name, linkage)
        n_clusters = df_sliced_cluster.index.get_level_values(1).unique().tolist()

        self.qmeans = {}
        self.gmeans = {}
        self.wmeans = {}
        self.pvmeans = {}

        for cluster_id in n_clusters:
            cluster_df = df_sliced_cluster.xs(
                cluster_id, level=1, axis=0, drop_level=False
            )
            numeric_data = cluster_df.select_dtypes(include=[np.number])

            # Store means for questions
            self.qmeans[cluster_id] = numeric_data.mean(axis=0)

            # Grand mean
            self.gmeans[cluster_id] = self.qmeans[cluster_id].mean()

            # Wind and PV means
            self.wmeans[cluster_id] = numeric_data.filter(regex="^W").mean().mean()
            self.pvmeans[cluster_id] = numeric_data.filter(regex="^PV").mean().mean()
            if printer:
                print(
                    f"+++ Statistics for Cluster {cluster_id} in region {self.region} +++\n"
                )
                print(
                    f"Descriptive statistics for Cluster {cluster_id} in {self.region}:\n{numeric_data.describe()}\n"
                )
                print(
                    f"Question means for Cluster {cluster_id} in {self.region}:\n{self.qmeans[cluster_id]}\n"
                )
                print(
                    f"Grand mean for Cluster {cluster_id} in {self.region}:\n{self.gmeans[cluster_id]}\n"
                )
                print(
                    f"Wind grand mean for Cluster {cluster_id} in {self.region}:\n{self.wmeans[cluster_id]}\n"
                )
                print(
                    f"PV grand mean for Cluster {cluster_id} in {self.region}:\n{self.pvmeans[cluster_id]}\n"
                )
                print("----------------------------------------------------")
        return {
            "gmeans": self.gmeans,
            "wmeans": self.wmeans,
            "pvmeans": self.pvmeans,
        }

    def cluster_count_by_category(
        self,
        column: str,
        slice_name: str = "landscapes",
        linkage: str = "ward",
        printer: bool = False,
    ) -> None:
        df_sliced_cluster = self.assign_clustering_to_df(slice_name, linkage)
        n_clusters = df_sliced_cluster.index.get_level_values(1).unique().tolist()

        if column not in self.valid_columns:
            raise ValueError(
                f"Invalid value for 'column': {column}.\n\nExpected one of {self.valid_columns}"
            )

        for cluster_id in n_clusters:
            cluster_df = df_sliced_cluster.xs(
                cluster_id, level=1, axis=0, drop_level=False
            )

            cluster_value_count = cluster_df[column].value_counts()

            total_count = df_sliced_cluster[column].value_counts()

            share = cluster_value_count.divide(total_count)
            if printer:
                print(f"CLUSTER {cluster_id}\n")
                print(
                    f"Counts by column '{column}' for Cluster {cluster_id} in {self.region}:\n{cluster_value_count}\n"
                )
                print(
                    f"Share of counts by column '{column}' for Cluster {cluster_id} in {self.region}:\n{share}\n"
                )
                print("----------------------------------------------------")

    def cluster_plot(
        self,
        fig_nr: int = 1,
        other_region=None,
        language: str = "en",
        save: bool = False,
    ) -> None:
        label_set = "cluster_plot"
        other_region = lauspree if self.short == "ingo" else ingo
        self.cluster_means()
        other_region.cluster_means()

        clusters = {
            self.region: self.assign_clustering_to_df(),
            other_region.region: other_region.assign_clustering_to_df(),
        }
        cluster_count = {
            self.region: clusters[self.region].groupby(level=1).size(),
            other_region.region: clusters[other_region.region].groupby(level=1).size(),
        }
        data = {self.region: self.qmeans, other_region.region: other_region.qmeans}

        means = {
            self.region: self.cluster_means(),
            other_region.region: other_region.cluster_means(),
        }

        index_list = self.qmeans[0].index.tolist()
        wind_list = [k for k in index_list if "W" in k]
        palette = [
            self.color_wind if x in wind_list else self.color_pv
            for x in self.qmeans[0].index
        ]

        # Initialize plot
        fig, axes = plt.subplots(2, 2, figsize=(10, 6), sharex=False, sharey=True)

        # Adjust spacing between rows
        plt.subplots_adjust(hspace=0.2)

        # Letter enumeration for titles
        titles = iter(string.ascii_uppercase)

        for i, (region_name, df) in enumerate(
            data.items()
        ):  # Iterate over subplots with i = 0, 1
            for j, cluster in enumerate(
                [df[0], df[1]]
            ):  # Iterate over clusters for each region with j = 0, 1
                cluster = cluster.reindex(self.order_questions_ls)
                # count information for title
                n_counts = cluster_count[region_name][
                    j
                ]  # Adjust to use the correct cluster index
                # barplot
                axes[i, j].bar(
                    cluster.index,
                    cluster.values,
                    color=palette,
                    edgecolor="k",
                    width=0.7,
                    linewidth=0.5,
                    zorder=2,
                )

                # Add grid (only y-axis)
                axes[i, j].grid(
                    True, axis="y", linestyle="-", linewidth=1, alpha=0.7, zorder=-1
                )
                axes[i, j].grid(False, axis="x")  # Explicitly disable the x-axis grid

                # Remove frame
                axes[i, j].spines["top"].set_visible(False)
                axes[i, j].spines["right"].set_visible(False)
                axes[i, j].spines["left"].set_visible(False)
                axes[i, j].spines["bottom"].set_visible(False)

                # Set title for subplots
                axes[i, j].set_title(
                    rf"$\mathbf{{{next(titles)}\ }}$"
                    + f"{region_name} - Cluster {j+1}\n(n={n_counts})",
                    pad=15,
                    fontsize=self.fontsizes_cluster["title"],
                    loc="left",
                )

                # Make x tick labels vertical
                plt.sca(axes[i, j])
                plt.xticks(rotation=45, ha="right", va="top")

                # Set y-tick range and labels
                axes[i, 0].set_yticks(range(0, 120, 20))
                axes[i, 0].set_yticklabels(
                    range(0, 120, 20), size=self.fontsizes_cluster["yticks"]
                )
                axes[i, 0].set_ylim(0, 100)
                axes[i, 0].set_ylabel(
                    "\n".join(
                        wrap(
                            self.translations[language][label_set]["ylabel"],
                            40,
                        )
                    ),
                    size=self.fontsizes_cluster["ylabel"],
                    labelpad=5,
                )

                # Add the horizontal red line and text annotation
                gmean_line = axes[i, j].axhline(
                    y=means[region_name]["gmeans"][j], color="k", linestyle="-", lw=1.25
                )

                # Add the blue horizontal line for wind mean
                axes[i, j].hlines(
                    y=means[region_name]["wmeans"][j],
                    xmin=-0.5,
                    xmax=10.5,
                    colors="#E8441A",
                    linestyles="--",
                    lw=1.25,
                )

                # Add the orange horizontal line for pv mean
                axes[i, j].hlines(
                    y=means[region_name]["pvmeans"][j],
                    xmin=10.5,
                    xmax=21.5,
                    colors="#E8441A",
                    linestyles="-.",
                    lw=1.25,
                )

                # Set the x tick labels
                x_dict = getattr(self, "landscapes_cluster_labels_dict_codes")[language]
                axes[i, j].set_xticks(range(len(self.qmeans[0])))
                axes[i, j].set_xticklabels(
                    [x_dict.get(tick, "") for tick in range(len(self.qmeans[0]))],
                    rotation=45,
                    ha="right",
                    va="top",
                    fontsize=8,
                )

                # Create custom legend handles and labels
                blue_line_obj = Line2D(
                    [],
                    [],
                    color="#E8441A",
                    linestyle="--",
                    lw=1.25,
                    label=self.translations[language][label_set]["legend_2"],
                )
                yellow_line_obj = Line2D(
                    [],
                    [],
                    color="#E8441A",
                    linestyle="-.",
                    lw=1.25,
                    label=self.translations[language][label_set]["legend_3"],
                )
                wind_bar_obj = mpl.patches.Patch(
                    color=self.color_wind, lw=1, fill=True, label="Wind"
                )
                pv_bar_obj = mpl.patches.Patch(
                    color=self.color_pv, lw=1, fill=True, label="PV"
                )

                # Add the custom handles and labels to the legend
                handles, labels = axes[0, 0].get_legend_handles_labels()
                handles += [
                    wind_bar_obj,
                    pv_bar_obj,
                    gmean_line,
                    blue_line_obj,
                    yellow_line_obj,
                ]
                labels += [
                    "Wind",
                    "PV",
                    self.translations[language][label_set]["legend_1"],
                    self.translations[language][label_set]["legend_2"],
                    self.translations[language][label_set]["legend_3"],
                ]

                fig.legend(
                    handles=handles,
                    labels=labels,
                    loc="lower center",
                    bbox_to_anchor=(0.5, -0.05),
                    ncols=len(handles),
                    fontsize=self.fontsizes_cluster["legend"],
                    frameon=False,
                )

                # Remove x and y ticks
                axes[i, j].tick_params(axis="x", length=0)  # Hide x ticks
                axes[i, j].tick_params(axis="y", length=0)  # Hide y ticks

                # Set the x-tick labels with a consistent font size across all axes
                for ax in fig.axes:
                    ax.tick_params(
                        axis="x", labelsize=8
                    )  # Adjust label size as needed for consistency
        fig.suptitle(
            f"{self.translations[language]["figure"]["fig_title"]} {fig_nr}",
            x=0.025,
            y=0.95,
            ha="left",
            fontsize=self.fontsizes_cluster["suptitle"],
            weight="bold",
        )
        plt.tight_layout()

        save_fn = f"X:/SmartArea/python/plots/charts/cluster/cluster_{language}.png"

        if save:
            check_existing_directory(save_fn)
            plt.savefig(save_fn, dpi=self.dpi, bbox_inches="tight")
        plt.show()

    ###RASTER###

    def gis_means(
        self,
        group: str,
        slice_name: str = "landscapes",
        save: bool = False,
        printer: bool = False,
    ) -> pd.DataFrame:
        valid_groups = ["landscapes", "id"]
        if group not in valid_groups:
            raise ValueError(
                f"Invalid value for group: {group}.\n\nExpected one of {valid_groups}"
            )

        # melt the data and remap columns
        df_melted = self.melt_data(slice_name)
        df_melted[slice_name] = df_melted[slice_name].replace(
            self.gis_dict
        )  # re-map column names to short names (RTL, LAS...) for gis

        # drop attribute rows so only value rows are left
        columns_to_drop = [*self.attributes_dict.values()][1:]
        df_gis = df_melted.drop(columns_to_drop, axis=1)

        # group by columns
        groupby_cols = (
            ["ID", slice_name, "energy"] if group == "id" else [slice_name, "energy"]
        )

        # Calculate means of the grouped columns
        grouped_means = df_gis.groupby(groupby_cols).mean()

        # Drop 'ID' if group is 'landscapes'
        if group == "landscapes" and "ID" in grouped_means.columns:
            grouped_means = grouped_means.drop("ID", axis=1)

        if save:
            out_fn = self.outpaths["excel"]
            check_existing_directory(out_fn)
            grouped_means.to_excel(f"{out_fn}{self.short}_gis_means_{group}.xlsx")
        if printer:
            print(
                f"Mean suitability scores for landscapes by {group} in region {self.region}:\n{grouped_means}\n"
            )

        return grouped_means

    def rasterize(
        self,
        group: str,
        landscape_to_create: List[str] = None,
        energy_to_create: List[str] = None,
        id_to_create: List[str] = None,
        slice_name: str = "landscapes",
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        valid_groups = ["landscapes", "id"]
        if group not in valid_groups:
            raise ValueError(
                f"Invalid value for energy: {group}.\n\nExpected one of {valid_groups}"
            )

        start_time = time.perf_counter()
        grouped_means = self.gis_means(group, slice_name)
        id_list = (
            grouped_means.index.get_level_values("ID").unique().tolist()
            if grouped_means.index.nlevels == 3
            else []
        )

        if landscape_to_create and not set(landscape_to_create).issubset(
            self.valid_ls_survey
        ):
            invalid_rasters = [
                raster
                for raster in landscape_to_create
                if raster not in self.valid_ls_survey
            ]
            raise ValueError(
                f"Invalid raster(s): {', '.join(invalid_rasters)}. Valid rasters are: {', '.join(self.valid_ls_survey)}."
            )

        for landscape in self.valid_ls_survey:
            # If `landscape_to_create` is None, process all raster
            # Otherwise, process only the raster in `landscape_to_create`
            if landscape_to_create and landscape not in landscape_to_create:
                continue

            for energy in self.energy:
                if energy_to_create and energy not in energy_to_create:
                    continue
                for i in id_list if id_list else [None]:
                    if id_to_create and i not in id_to_create:
                        continue

                    print(
                        f"{landscape} {energy}: {grouped_means.xs(
                    (i, landscape, energy) if i else (landscape, energy)
                    ).iloc[0]}"
                    )

                    if i:
                        shape_fn = f"{self.outpaths['shape']}shape_id/{self.short}_ID{str(i)}_{energy}_{landscape}.shp"
                        save_fn = f"{self.outpaths['raster']}raster_id/single_value_raster/{self.short}_ID{str(i)}_{energy}_{landscape}.tif"
                        plot_title = f"Mean value for {landscape} and {energy} and ID{i} in {self.short}"

                    else:
                        shape_fn = f"{self.outpaths['shape']}shape_landscape/{self.short}_{energy}_{landscape}_mean.shp"
                        save_fn = f"{self.outpaths['raster']}raster_landscape/{self.short}_{energy}_{landscape}_mean.tif"
                        plot_title = (
                            f"Mean value for {landscape} and {energy} in {self.short}"
                        )

                    if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                        with rio.open(save_fn) as src:
                            raster = src.read(1)
                        if plotter:
                            self.quick_plot("raster", raster, plot_title)
                        continue

                    # actually creating file from here
                    start_time = time.perf_counter()
                    self.create_ls(
                        shapes_to_create=[landscape],
                        save=True,
                        plotter=False,
                        silent=True,
                        overwrite=False,
                        overwrite_all=False,
                    )
                    gdf = gpd.read_file(f"{self.outpaths['ls']}{landscape}.shp")
                    if landscape == "TIF":
                        gdf = gdf[
                            ~gdf["AREA_CODE"].isin([2510, 2511, 2512, 2513, 2519])
                        ]
                    if gdf.crs != self.crs:
                        gdf = gdf.to_crs(self.crs)

                    if "val_mean" not in gdf.columns:  # check if field exists
                        gdf["val_mean"] = None  # initialize field, float, two decimals
                        gdf["val_mean"] = gdf["val_mean"].astype("float64").round(2)

                    gdf["val_mean"] = grouped_means.xs(
                        (i, landscape, energy) if i else (landscape, energy)
                    ).iloc[0]

                    if save:
                        for out_fn in [shape_fn, save_fn]:
                            check_existing_directory(out_fn)
                        gdf.to_file(shape_fn, driver="ESRI Shapefile", mode="w")

                        aoi = gpd.read_file(
                            f"{self.filepaths['aoi']}"
                        )  # Load aoi shapefile for raster creating/saving
                        raster = create_raster(
                            gdf, "val_mean", save_fn, aoi, 100, self.crs
                        )
                    if plotter:
                        self.quick_plot("raster", raster, plot_title)
                    print(
                        f"Done! Created file {save_fn.split('/')[-1]} and {shape_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
                    )

        end_time = time.perf_counter()
        print(
            f"+++ rasterize for {group} in region {self.region} completed in {end_time - start_time:0.2f} seconds +++"
        )

    def raster_mean(
        self,
        group: str,
        energy_to_create: Optional[Union[str, List[str]]] = None,
        id_to_create: Optional[Union[str, List[str]]] = None,
        slice_name: str = "landscapes",
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> Dict[str, np.ndarray]:
        energy_to_create = convert_string_to_list(energy_to_create)
        id_to_create = convert_string_to_list(id_to_create)
        start_time = time.perf_counter()
        valid_groups = ["landscapes", "id"]
        if group not in valid_groups:
            raise ValueError(
                f"Invalid value for energy: {group}.\n\nExpected one of {valid_groups}"
            )

        rasters_output = {}

        if group == "landscapes":
            raster_dir = f"{self.outpaths['raster']}raster_landscape/*.tif"
            raster_pathlist = glob.glob(raster_dir)

            dict_processing_loop = {
                energy: [k for k in raster_pathlist if energy in k]
                for energy in self.energy
            }

            for energy, paths_list in dict_processing_loop.items():
                if energy_to_create and energy not in energy_to_create:
                    continue
                save_fn = f"{self.outpaths['raster']}raster_final/{self.short}_landscapes_{energy}_mean.tif"
                plot_title = f"Suitability map for {energy} in {self.short}"

                if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                    with rio.open(save_fn) as src:
                        raster = src.read(1)
                    if plotter:
                        self.quick_plot("raster", raster, plot_title, self.cmap_raster)
                    rasters_output[energy] = raster
                    continue

                # actually creating file from here
                start_time_loop = time.perf_counter()
                self.rasterize(
                    group=group,
                    save=True,
                    plotter=False,
                    silent=True,
                    overwrite=overwrite_all,
                    overwrite_all=overwrite_all,
                )
                check, missing = check_substring_list(self.valid_ls_survey, paths_list)
                if not check:
                    self.rasterize(
                        group=group,
                        raster_to_create=missing,
                        energy_to_create=[energy],
                        save=True,
                        silent=True,
                        plotter=False,
                    )
                    paths_list = [k for k in glob.glob(raster_dir) if energy in k]

                rasters = [rio.open(path).read(1) for path in paths_list]

                out_mean = np.nanmean(rasters, axis=0)

                with rio.open(paths_list[0]) as src:
                    meta = src.meta.copy()

                if plotter:
                    self.quick_plot("raster", out_mean, plot_title, self.cmap_raster)
                if save:
                    check_existing_directory(save_fn)
                    with rio.open(save_fn, "w+", **meta) as dst:
                        dst.write(out_mean.astype(rio.float32), 1)

                end_time_loop = time.perf_counter()
                print(
                    f"file '{save_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds\n"
                )

                rasters_output[energy] = out_mean

        if group == "id":
            raster_dir = f"{self.outpaths['raster']}raster_id/single_value_raster/*.tif"
            raster_pathlist = glob.glob(raster_dir)
            id_list = [
                str(k)
                for k in self.df_survey.index.get_level_values("ID").unique().tolist()
            ]

            dict_processing_loop = {
                int(key): {
                    energy: [
                        k for k in raster_pathlist if energy in k and f"_ID{key}_" in k
                    ]
                    for energy in self.energy
                }
                for key in id_list
            }

            for i, energy_dict in dict_processing_loop.items():
                if id_to_create and str(i) not in id_to_create:
                    continue
                for energy, paths_list in energy_dict.items():
                    if energy_to_create and energy not in energy_to_create:
                        continue
                    save_fn = f"{self.outpaths['raster']}raster_id/{self.short}_ID{i}_{energy}_mean.tif"
                    plot_title = (
                        f"Suitability map for ID{i} and {energy} in {self.short}"
                    )

                    if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                        with rio.open(save_fn) as src:
                            raster = src.read(1)
                        if plotter:
                            self.quick_plot(
                                "raster", raster, plot_title, self.cmap_raster
                            )
                        rasters_output[energy] = raster
                        continue

                    # actually creating file from here
                    start_time_loop = time.perf_counter()
                    paths_list = [
                        k for k in paths_list if energy in k and f"_ID{i}_" in k
                    ]
                    check, missing = check_substring_list(
                        self.valid_ls_survey, paths_list
                    )
                    if not check:
                        self.rasterize(
                            group=group,
                            landscape_to_create=missing,
                            energy_to_create=[energy],
                            id_to_create=[i],
                            save=True,
                            silent=True,
                            plotter=False,
                        )
                        paths_list = [
                            k
                            for k in glob.glob(raster_dir)
                            if energy in k and f"_ID{i}_" in k
                        ]

                    rasters = [
                        rio.open(path).read(1)
                        for path in paths_list
                        if energy in path and f"_ID{i}_" in path
                    ]

                    out_mean = np.nanmean(rasters, axis=0)

                    with rio.open(paths_list[0]) as src:
                        meta = src.meta.copy()
                    if plotter:
                        self.quick_plot(
                            "raster", out_mean, plot_title, self.cmap_raster
                        )
                    if save:
                        check_existing_directory(save_fn)
                        with rio.open(save_fn, "w+", **meta) as dst:
                            dst.write(out_mean.astype(rio.float32), 1)

                    end_time_loop = time.perf_counter()
                    print(
                        f"file '{save_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds\n"
                    )

                    rasters_output[energy] = out_mean

        return rasters_output

    def raster_mean_subset_by_id(
        self,
        data: str,
        column: str = None,
        linkage: str = "ward",
        subset_to_create: List[str] = None,
        energy_to_create: List[str] = None,
        slice_name: str = "landscapes",
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        valid_data = ["cluster", "columns"]
        if data not in valid_data:
            raise ValueError(
                f"Invalid value for 'data': {data}.\n\nExpected one of {valid_data}"
            )

        if data == "cluster":
            subsets = [*self.get_cluster_ids(slice_name, linkage).keys()]
            id_lists = [*self.get_cluster_ids(slice_name, linkage).values()]

        if data == "columns":
            valid_columns = {"field", "category"}
            if column not in valid_columns:
                raise ValueError(
                    f"Invalid value for 'column': {column}\n\nExpected one of {valid_columns}"
                )
            subsets = [*self.subset_id(column).keys()]
            id_lists = [*self.subset_id(column).values()]

        if subset_to_create and subset_to_create not in subsets:
            raise ValueError(
                f"Invalid value for 'subset_to_create': {subset_to_create}\n\nExpected one of {subsets}"
            )

        raster_dir = f"{self.outpaths['raster']}raster_id/*.tif"
        raster_pathlist = glob.glob(raster_dir)

        # creating a defaultdict for each subset with the following structure: {subset: default: []}, so it can be filled with energy and id lists in the next step
        dict_processing_loop = {subset: defaultdict(list) for subset in subsets}
        # filling the defaultdicts with data
        for subset in subsets:
            for energy in self.energy:
                for i in id_lists[subsets.index(subset)]:
                    dict_processing_loop[subset][energy].extend(
                        k for k in raster_pathlist if energy in k and f"_ID{i}_" in k
                    )

        for subset, energy_dict in dict_processing_loop.items():
            if subset_to_create and subset not in subset_to_create:
                continue
            for energy, paths_list in energy_dict.items():
                if energy_to_create and energy not in energy_to_create:
                    continue

                if data == "cluster":
                    save_fn = f"{self.outpaths['raster']}raster_cluster/{self.short}_cluster{subset}_{energy}_mean.tif"
                    plot_title = f"Suitability map for Cluster {int(subset)+1} and {energy} in {self.short}"
                if data == "columns":
                    save_fn = f"{self.outpaths['raster']}raster_subset/{column}/{self.short}_{subset}_{energy}_mean.tif"
                    plot_title = f"Suitability map for group {subset} and {energy} in {self.short}"

                if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                    with rio.open(save_fn) as src:
                        raster = src.read(1)
                    if plotter:
                        self.quick_plot("raster", raster, plot_title, self.cmap_raster)
                    continue

                # actually creating file from here
                start_time_loop = time.perf_counter()

                check_list = ["_ID" + k + "_" for k in id_lists[subsets.index(subset)]]
                check, missing = check_substring_list(check_list, paths_list)
                missing = [re.sub(r"_ID(\d+)_", r"\1", k) for k in missing]
                if not check:
                    self.raster_mean(
                        group="id",
                        energy_to_create=energy,
                        id_to_create=missing,
                        save=True,
                        plotter=False,
                        silent=True,
                        overwrite=overwrite,
                    )
                    paths_list = [
                        k
                        for k in glob.glob(raster_dir)
                        for i in id_lists[subsets.index(subset)]
                        if energy in k and f"_ID{i}_" in k
                    ]
                rasters = [
                    rio.open(path).read(1) for path in paths_list if energy in path
                ]

                out_mean = np.nanmean(rasters, axis=0)

                with rio.open(paths_list[0]) as src:
                    meta = src.meta.copy()
                if plotter:
                    self.quick_plot("raster", out_mean, plot_title, self.cmap_raster)
                if save:
                    check_existing_directory(save_fn)
                    with rio.open(save_fn, "w+", **meta) as dst:
                        dst.write(out_mean.astype(rio.float32), 1)

                end_time_loop = time.perf_counter()
                print(
                    f"file '{save_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds\n"
                )

    ###MAPS###

    def read_raster(
        self,
        energy: str,
        landscape: Optional[str] = None,
        category: Optional[str] = None,
        field: Optional[str] = None,
        id_nr: Optional[int] = None,
        cluster: Optional[int] = None,
        agreement: Optional[str] = None,
        match: bool = False,
        comparison: bool = False,
    ) -> Union[
        np.ndarray,
        Tuple[float, float, float, float],
        float,
        float,
    ]:
        if energy not in self.energy:
            raise ValueError(
                f"Invalid value for energy: {energy}.\n\nExpected one of {self.energy}"
            )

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

        if landscape is not None and landscape not in self.valid_ls_survey:
            raise ValueError(
                f"Invalid value for landscape: {landscape}.\n\nExpected one of {self.valid_ls_survey}"
            )
        if category is not None and category not in self.valid_categories:
            raise ValueError(
                f"Invalid value for category: {category}.\n\nExpected one of {self.valid_categories}"
            )
        if field is not None and field not in self.valid_fields:
            raise ValueError(
                f"Invalid value for field: {field}.\n\nExpected one of {self.valid_fields}"
            )
        if id_nr is not None and id_nr not in self.valid_ids:
            raise ValueError(
                f"Invalid value for id_number: {id_nr}.\n\nExpected one of {self.valid_ids}"
            )
        if cluster is not None and cluster not in self.valid_clusters:
            raise ValueError(
                f"Invalid value for cluster: {cluster}.\n\nExpected one of {self.valid_clusters}"
            )
        if agreement is not None and agreement not in self.valid_restrictions_plot:
            raise ValueError(
                f"Invalid value for agreement: {agreement}.\n\nExpected one of {self.valid_restrictions_plot}"
            )

        if landscape is not None:
            raster_path = f"{self.outpaths["raster"]}raster_landscape/{self.short}_{energy}_{landscape}_mean.tif"
        elif category is not None:
            raster_path = f"{self.outpaths["raster"]}raster_subset/category/{self.short}_{category}_{energy}_mean.tif"
        elif field is not None:
            raster_path = f"{self.outpaths["raster"]}raster_subset/field/{self.short}_{field}_{energy}_mean.tif"
        elif id_nr is not None:
            raster_path = f"{self.outpaths["raster"]}raster_id/{self.short}_ID{str(id_nr)}_{energy}_mean.tif"
        elif cluster is not None:
            raster_path = f"{self.outpaths["raster"]}raster_cluster/{self.short}_cluster{str(cluster)}_{energy}_mean.tif"
        elif agreement is not None:
            raster_path = f"{self.outpaths['restriction']}raster/raster_endprodukt/{self.short}_{energy}_{agreement}_agreement.tif"
        elif match:
            raster_path = f"{self.outpaths['restriction']}raster/raster_endprodukt/{self.short}_{energy}_match_categorical.tif"
        elif comparison:
            raster_path = f"{self.outpaths['restriction']}raster/raster_endprodukt/{self.short}_{energy}_comparison_categorical.tif"
        else:
            raster_path = f"{self.outpaths["raster"]}raster_final/{self.short}_landscapes_{energy}_mean.tif"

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
        # Define the fixed color mapping
        with rio.open(
            f"{self.outpaths['restriction']}raster/raster_endprodukt/{self.short}_{energy}_comparison_categorical.tif"
        ) as src:
            encoded_raster = src.read(1)

        unique_values = np.unique(encoded_raster)
        unique_values = unique_values[
            unique_values != src.nodata
        ]  # remove nodata from list

        # Ensure values are sorted and mapped correctly
        sorted_values = sorted(unique_values)
        color_list = [self.category_colors[val] for val in sorted_values]
        custom_cmap = ListedColormap(color_list)
        # Add one more boundary than the number of unique values
        boundaries = np.append(sorted_values, sorted_values[-1] + 1)
        norm = BoundaryNorm(boundaries, custom_cmap.N, clip=True)
        ticks = sorted_values

        return custom_cmap, norm, ticks

    def plot_raster(
        self,
        energy: str,
        agreement: str = None,
        match: bool = False,
        comparison: bool = False,
    ) -> None:
        if agreement == "merged":
            cmap, norm = self.colormap_agreement(agreement)
        elif agreement == "exc":
            cmap, norm = self.colormap_agreement(agreement)
        elif agreement == "res":
            cmap, norm = self.colormap_agreement(agreement)
        elif agreement == "free":
            cmap, norm = self.colormap_agreement(agreement)
        elif match:
            cmap = ListedColormap(
                ["none", "red", "green"]
            )  # 0=Transparent, 1=Red, 2=Green
            norm = mpl.colors.Normalize(vmin=0, vmax=2)
        elif comparison:
            cmap, norm, ticks = self.define_custom_colormap(energy=energy)
        else:
            cmap = self.cmap_raster
            norm = mpl.colors.Normalize(vmin=0, vmax=100)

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
        agreement: str = None,
        match: bool = False,
        comparison: bool = False,
    ) -> None:
        if agreement == "merged":
            cmap, norm = self.colormap_agreement(agreement)
            ticks = [150, 250, 350]
            tick_labels = self.translations[language]["map_agreement_merged"][
                "tick_labels"
            ]
            label = self.translations[language]["map_general"]["colorbar_agreement"]
        elif agreement == "exc":
            cmap, norm = self.colormap_agreement(agreement)
            ticks = [0, 50, 100]
            tick_labels = self.translations[language]["map_agreement_exc"][
                "tick_labels"
            ]
            label = self.translations[language]["map_general"]["colorbar_agreement"]
        elif agreement == "res":
            cmap, norm = self.colormap_agreement(agreement)
            ticks = [0, 50, 100]
            tick_labels = self.translations[language]["map_agreement_res"][
                "tick_labels"
            ]
            label = self.translations[language]["map_general"]["colorbar_agreement"]
        elif agreement == "free":
            cmap, norm = self.colormap_agreement(agreement)
            ticks = [0, 50, 100]
            tick_labels = self.translations[language]["map_agreement_free"][
                "tick_labels"
            ]
            label = self.translations[language]["map_general"]["colorbar_agreement"]
        elif match:
            cmap = ListedColormap(["red", "green"])  # 0=Transparent, 1=Red, 2=Green
            norm = mpl.colors.Normalize(vmin=1, vmax=2)
            ticks = [1.25, 1.75]
            tick_labels = self.translations[language]["map_match"]["tick_labels"]
            label = ""
        elif comparison:
            cmap, norm, ticks = self.define_custom_colormap(energy=energy)
            tick_labels = ticks
            ticks = np.array(ticks)
            midpoints = (ticks[:-1] + ticks[1:]) / 2
            midpoints = np.append(midpoints, ticks[-1] + 0.5)
            ticks = midpoints
            label = self.translations[language]["map_comparison"]["colorbar_label"]
        else:
            cmap = self.cmap_raster
            vmin = 0
            vmax = 100
            ticks = [0, 20, 40, 60, 80, 100]
            tick_labels = [str(x) for x in ticks]
            norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)
            label = self.translations[language]["map_general"]["colorbar"]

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
            mpl.cm.ScalarMappable(norm=norm, cmap=cmap),
            cax=cbax,
            orientation="horizontal",
            label=label,
        )

        # Manually set the tick positions
        self.cbar.set_ticks(ticks)
        self.cbar.set_ticklabels(tick_labels)

        # Add minor ticks at segment boundaries (example: 100, 200, 300, 400)
        if agreement == "merged":
            segment_ends = [100, 200, 300, 400]
            self.cbar.ax.tick_params(which="minor", length=5, width=1.5, color="black")
            self.cbar.set_ticks(segment_ends, minor=True)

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

    def read_shape(
        self,
        energy: str,
        restriction: str,
        level: str,
    ) -> gpd.GeoDataFrame:
        if energy not in self.energy:
            raise ValueError(
                f"Invalid value for energy: {energy}.\n\nExpected one of {self.energy}"
            )
        if restriction not in self.valid_restrictions_plot:
            raise ValueError(
                f"Invalid value for restriction: {restriction}.\n\nExpected one of {self.valid_restrictions_plot}"
            )
        if level not in self.valid_levels:
            raise ValueError(
                f"Invalid value for level: {level}.\n\nExpected one of {self.valid_levels}"
            )
        self.shp = gpd.read_file(
            f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_{restriction}_{level}.shp"
        )
        return self.shp

    def plot_shape(self, restriction: str, language: str) -> None:
        if restriction == "free":
            color = "#09B054"
            handle = mpl.patches.Patch(
                color=color,
                lw=0,
                label=self.translations[language]["legend_restriction_single"][
                    restriction
                ],
            )
            self.handles.append(handle)
        elif restriction == "res":
            color = "#FDC000"
            handle = mpl.patches.Patch(
                color=color,
                lw=0,
                label=self.translations[language]["legend_restriction_single"][
                    restriction
                ],
            )
            self.handles.append(handle)
        elif restriction == "exc":
            color = "#C00505"
            handle = mpl.patches.Patch(
                color=color,
                lw=0,
                label=self.translations[language]["legend_restriction_single"][
                    restriction
                ],
            )
            self.handles.append(handle)
        else:
            color = self.shp["status"].map(self.cmap_shape)
            for keys, colors in self.cmap_shape.items():
                handle = mpl.patches.Patch(
                    color=colors,
                    lw=0,
                    label=self.translations[language]["legend_restriction"][keys],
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

    def plot_aoi(self, language) -> None:
        aoi = gpd.read_file(self.filepaths["aoi"])
        color = "black"
        lw = 1.5
        aoi.plot(color="none", lw=lw, edgecolor=color, ax=self.ax, zorder=5)
        translation_vars = {"region": self.region}
        handle = mpl.patches.Patch(
            color=color,
            lw=lw,
            fill=False,
            label=translate(
                self.translations, language, "map_general", "region", **translation_vars
            ),
        )
        self.handles.append(handle)

    def plot_aoi_county(self, language) -> None:
        aoi = gpd.read_file(self.filepaths["aoi_county"])
        color = "black"
        lw = 1.5
        aoi.plot(color="none", lw=lw, edgecolor=color, ax=self.ax, zorder=5)
        handle = mpl.patches.Patch(
            color=color,
            lw=lw,
            fill=False,
            label=self.translations[language]["map_general"]["county"],
        )
        self.handles.append(handle)

    def plot_texc(self, language: str) -> None:
        texc = gpd.read_file(f"{self.outpaths['lq']}EXC.shp")
        texc = texc.to_crs(self.crs)
        color = "grey"
        lw = 0
        alpha = 1
        texc.plot(color=color, lw=lw, alpha=alpha, ax=self.ax, zorder=4)
        handle = mpl.patches.Patch(
            color=color,
            lw=lw,
            fill=True,
            alpha=alpha,
            label=self.translations[language]["map_general"]["texc"],
        )
        self.handles.append(handle)

    def plot_wind_zones(self, language: str) -> None:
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
            label=self.translations[language]["map_general"]["wind zones"],
        )
        self.handles.append(handle)

    def plot_wea(self, language: str) -> None:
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
            label=self.translations[language]["map_general"]["wea"],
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

    def add_legend(self) -> None:
        # Add the legend to the plot for the shapefiles, handles created above in function
        if self.short == "lauspree":
            self.ax.legend(
                handles=self.handles,
                loc="upper right",
                frameon=False,
                fontsize=self.fontsizes_map["legend"],
            )
        if self.short == "ingo":
            self.ax.legend(
                handles=self.handles,
                loc="lower left",
                frameon=False,
                fontsize=self.fontsizes_map["legend"],
            )

    def annotate_categories(self, language: str) -> None:
        self.fig.text(
            s=self.translations[language]["annotation_categories"]["text"],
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
        landscape: str = None,
        category: str = None,
        field: str = None,
        id_nr: int = None,
        cluster: int = None,
        agreement: str = None,
        match: bool = False,
        comparison: bool = False,
        restriction: str = None,
        level: str = None,
    ) -> None:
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
                "samplesize": self.samplesize,
            }
        elif category is not None:
            label_set = "map_category"
            n_category = self.get_count("category")[category]
            category_name = self.translations_columns[language]["category"][category]
            translation_vars = {
                "category_name": (
                    category_name.lower() if language == "en" else category_name
                ),
                "n_category": n_category,
            }
        elif field is not None:
            label_set = "map_field"
            n_field = self.get_count("field")[field]
            field_name = self.translations_columns[language]["field"][field]
            translation_vars = {
                "field_name": (field_name.lower() if language == "en" else field_name),
                "n_field": n_field,
            }
        elif id_nr is not None:
            label_set = "map_id"
            translation_vars = {"id_nr": str(id_nr)}
        elif cluster is not None:
            label_set = "map_cluster"
            cluster_id_dict = self.get_cluster_ids()
            n_cluster = len(cluster_id_dict[str(cluster)])
            cluster_name = str(int(cluster) + 1)
            translation_vars = {
                "cluster_name": cluster_name,
                "n_cluster": n_cluster,
            }
        elif agreement == "merged":
            label_set = "map_agreement_merged"
            translation_vars = {"samplesize": self.samplesize}
        elif agreement == "exc":
            label_set = "map_agreement_exc"
            translation_vars = {"samplesize": self.samplesize}
        elif agreement == "res":
            label_set = "map_agreement_res"
            translation_vars = {"samplesize": self.samplesize}
        elif agreement == "free":
            label_set = "map_agreement_free"
            translation_vars = {"samplesize": self.samplesize}
        elif match:
            label_set = "map_match"
            translation_vars = {"samplesize": self.samplesize}
        elif comparison:
            label_set = "map_comparison"
            translation_vars = {"samplesize": self.samplesize}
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
            translation_vars = {"samplesize": self.samplesize}

        if input_data == "raster":
            translation_vars.update(
                {
                    "energy_name": energy_name,
                    "region": self.region,
                    "minval": self.minval,
                    "maxval": self.maxval,
                }
            )
        elif input_data == "shape":
            translation_vars.update(
                {
                    "energy_name": energy_name,
                    "region": self.region,
                }
            )

        self.ax.set_title(
            translate(
                self.translations, language, label_set, "title", **translation_vars
            ),
            fontweight="bold",
            size=self.fontsizes_map["title"],
            pad=25,
            loc="center",
        )

    def save_fig(
        self,
        energy: str,
        language: str,
        landscape: str = None,
        category: str = None,
        field: str = None,
        id_nr: int = None,
        cluster: int = None,
        agreement: str = None,
        match: bool = False,
        comparison: bool = False,
        restriction: str = None,
        level: str = None,
        save: bool = False,
    ) -> None:

        if landscape is not None:
            save_fn = f"{self.outpaths['plots']}maps_landscape/{self.short}_{landscape}_{energy}_{language}.png"
        elif category is not None:
            save_fn = f"{self.outpaths['plots']}maps_category/{self.short}_{category}_{energy}_{language}.png"
        elif field is not None:
            save_fn = f"{self.outpaths['plots']}maps_field/{self.short}_{field}_{energy}_{language}.png"
        elif id_nr is not None:
            save_fn = f"{self.outpaths['plots']}maps_id/{self.short}_ID{str(id_nr)}_{energy}_{language}.png"
        elif cluster is not None:
            save_fn = f"{self.outpaths['plots']}maps_cluster/{self.short}_cluster{str(cluster)}_{energy}_{language}.png"
        elif agreement is not None:
            save_fn = f"{self.outpaths['plots']}comparison/{self.short}_agreement_{agreement}_{energy}_{language}.png"
        elif match:
            save_fn = f"{self.outpaths['plots']}comparison/{self.short}_match_{energy}_{language}.png"
        elif comparison:
            save_fn = f"{self.outpaths['plots']}comparison/{self.short}_comparison_{energy}_{language}.png"
        elif restriction is not None:
            save_fn = f"{self.outpaths['plots']}restrictions/{self.short}_{energy}_{restriction}_{level}_{language}.png"
        else:
            save_fn = (
                f"{self.outpaths['plots']}maps_all/{self.short}_{energy}_{language}.png"
            )

        if save:
            check_existing_directory(save_fn)
            plt.savefig(save_fn, dpi=self.dpi, bbox_inches="tight")

    def plot(
        self,
        input_data: Literal["raster", "shape"],
        energy: str,
        landscape: str = None,
        category: str = None,
        field: str = None,
        id_nr: int = None,
        cluster: int = None,
        agreement: str = None,
        match: bool = False,
        comparison: bool = False,
        restriction: str = None,
        level: str = None,
        plot_county: bool = False,
        plot_texc: bool = True,
        plot_wea: bool = False,
        plot_wea_zones: bool = False,
        language: str = "en",
        save: bool = False,
    ):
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
            if energy == "wind" and self.short == "lauspree":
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
            self.colorbar(energy, language, agreement, match, comparison)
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
        landscape: str = None,
        category: str = None,
        field: str = None,
        id_nr: int = None,
        cluster: int = None,
        restriction: str = None,
        level: str = None,
        plot_county: bool = False,
        plot_texc: bool = True,
        plot_wea: bool = False,
        plot_wea_zones: bool = False,
        region_title: bool = True,
        language: str = "en",
        save: bool = False,
    ) -> None:
        """Plots both wind and PV energy maps side by side using subplots."""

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
            if energy == "wind" and self.short == "lauspree":
                if plot_wea_zones:
                    self.plot_wind_zones(language)

            # Remove ticks and labels of map
            self.xy_labels_ticks()
            # Add title for each subplot

            title_prefix = (
                f"{self.region} - {energy_name}" if region_title else f"{energy_name}"
            )
            if landscape is not None:
                title = (
                    rf"$\mathbf{{{next(titles_letter)}\ }}$"
                    + f"{title_prefix}\n{self.translations[language]["map_general"]["landscape"]} {landscape}"
                )
                save_fn = f"{self.outpaths['plots']}/maps_landscape/comparison_{self.short}_{landscape}_{language}.png"
            elif category is not None:
                n_category = self.get_count("category")[category]
                title = (
                    rf"$\mathbf{{{next(titles_letter)}\ }}$"
                    + f"{title_prefix}\n{self.translations[language]["map_general"]["category"]}: {self.translations_columns[language]["category"][category]} (n={n_category})"
                )
                save_fn = f"{self.outpaths['plots']}/maps_field/comparison_{self.short}_{category}_{language}.png"

            elif field is not None:
                n_field = self.get_count("field")[field]
                title = (
                    rf"$\mathbf{{{next(titles_letter)}\ }}$"
                    + f"{title_prefix}\n{self.translations[language]["map_general"]["field"]}: {self.translations_columns[language]["field"][field]} (n={n_field})"
                )
                save_fn = f"{self.outpaths['plots']}/maps_field/comparison_{self.short}_{field}_{language}.png"

            elif id_nr is not None:
                title = (
                    rf"$\mathbf{{{next(titles_letter)}\ }}$"
                    + f"{title_prefix}\nID{str(id_nr)}"
                )
                save_fn = f"{self.outpaths['plots']}/maps_id/comparison_{self.short}_{str(id_nr)}_{language}.png"

            elif cluster is not None:
                cluster_id_dict = self.get_cluster_ids()
                n_cluster = len(cluster_id_dict[str(cluster)])
                title = (
                    rf"$\mathbf{{{next(titles_letter)}\ }}$"
                    + f"{title_prefix}\nCluster {str(cluster+1)} (n={n_cluster})"
                )
                save_fn = f"{self.outpaths['plots']}/maps_cluster/comparison_{self.short}_{str(cluster+1)}_{language}.png"

            else:
                title_text = (
                    f"{title_prefix} (N = {self.samplesize})"
                    if input_data == "raster"
                    else f"{title_prefix}"
                )
                title = rf"$\mathbf{{{next(titles_letter)}\ }}$" + title_text
                save_fn = f"{self.outpaths['plots']}/maps_all/comparison_{self.short}_{input_data}_{language}.png"

            self.ax.set_title(
                title,
                loc="left",
                size=self.fontsizes_map["title"],
                pad=25,
            )

            self.north_arrow()
            self.inset_map()
            if input_data == "raster":
                self.colorbar(energy=energy, language=language)
            self.scalebar()
            self.annotate_crs()
            self.add_legend()
            self.ax.spines[:].set_visible(False)

            if self.short == "ingo":
                x = 0.05
                y = 1.06
            if self.short == "lauspree":
                x = 0
                y = 1.06

            if input_data == "raster":
                print(f"{energy}:\nminval = {self.minval}\nmaxval = {self.maxval}")

        if save:
            check_existing_directory(save_fn)
            plt.savefig(save_fn, dpi=self.dpi, bbox_inches="tight")

        plt.show()

        end_time = time.perf_counter()
        print(f"Comparison plot completed in {end_time - start_time:0.2f} seconds")

        # Turn off LaTeX rendering for the rest of the script
        rcParams["text.usetex"] = False  # Turn off LaTeX rendering

    def plot_naked(
        self,
        energy: str,
        save: bool = False,
    ) -> None:
        self.read_raster(energy)
        self.subplot()

        # plot raster as image
        self.plot_raster()

        self.plot_aoi()

        # remove spines from map layout
        self.ax.spines[:].set_visible(False)

        # remove ticks and labels of map
        self.xy_labels_ticks()

        self.save_fig(energy, save)

    ###RESTRICTIONS###

    def validate_inputs(
        self,
        energy: Optional[str] = None,
        restrictions: Optional[Union[str, List[str]]] = None,
    ) -> None:
        if energy and energy not in self.energy:
            raise ValueError(
                f"Invalid value for energy: {energy}.\n\nExpected one of {self.energy}"
            )
        if restrictions:
            restrictions = convert_string_to_list(restrictions)
            for restriction in restrictions:
                if restriction not in self.key_list_restrictions:
                    raise ValueError(
                        f"Invalid value for restriction: {restriction}.\n\nExpected one of {self.key_list_restrictions}"
                    )

    def read_shape_lq(self) -> gpd.GeoDataFrame:
        return gpd.read_file(f"{self.outpaths['full']}LQ.shp")

    def select_restrictions_shape(
        self,
        energy: str,
        restrictions: Union[str, List[str]],
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> Dict[str, gpd.GeoDataFrame]:
        restrictions = convert_string_to_list(restrictions)
        self.validate_inputs(energy=energy, restrictions=restrictions)

        restriction_shapes = {}
        for restriction in restrictions:
            save_fn = f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_{restriction}_base.shp"
            plot_title = f"Shape for {energy} {restriction} in {self.region}"
            if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                shp = gpd.read_file(save_fn)
                if plotter:
                    self.quick_plot("shape", shp, plot_title)
                restriction_shapes[restriction] = shp
                continue

            # actually creating file from here
            start_time = time.perf_counter()
            restriction_ac_list = self.area_codes_restriction[energy][restriction]
            shp_lq = self.read_shape_lq()
            selected_shp = shp_lq[shp_lq["AREA_CODE"].isin(restriction_ac_list)]

            if save:
                check_existing_directory(save_fn)
                selected_shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")

            print(
                f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
            )
            restriction_shapes[restriction] = selected_shp

        return restriction_shapes

    def dissolve_texc(
        self,
        save: bool = False,
        silent: bool = True,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> gpd.GeoSeries:
        save_fn = f"{self.outpaths['lq']}EXC_dissolved.shp"
        if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
            shp_texc = gpd.read_file(save_fn)
            return shp_texc

        start_time = time.perf_counter()
        shp_texc = gpd.read_file(f"{self.outpaths["lq"]}EXC.shp").dissolve()[
            ["geometry"]
        ]
        shp_texc["status"] = "technical exclusion"

        if save:
            check_existing_directory(save_fn)
            shp_texc.to_file(save_fn, driver="ESRI Shapefile", mode="w")

        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return shp_texc

    def dissolve_shp(
        self,
        energy: str,
        restrictions: Union[str, List[str]],
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> Dict[str, gpd.GeoSeries]:
        restrictions = convert_string_to_list(restrictions)
        self.validate_inputs(energy=energy, restrictions=restrictions)

        dissolved_shapes = {}
        for restriction in restrictions:
            save_fn = f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_{restriction}_dissolved.shp"
            plot_title = f"Dissolved shape for {energy} {restriction} in {self.region}"
            if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                shp = gpd.read_file(save_fn)
                if plotter:
                    self.quick_plot("shape", shp, plot_title)
                dissolved_shapes[restriction] = shp
                continue

            # actually creating file from here
            start_time = time.perf_counter()
            shp = self.select_restrictions_shape(
                energy,
                restriction,
                save=True,
                plotter=False,
                silent=True,
                overwrite=overwrite_all,
                overwrite_all=overwrite_all,
            )[restriction]
            shp_dissolved = shp.dissolve()
            if plotter:
                self.quick_plot(
                    "shape",
                    shp_dissolved,
                    f"Dissolved shape for {energy} {restriction} in {self.region}",
                )
            if save:
                check_existing_directory(save_fn)
                shp_dissolved[["geometry"]].to_file(
                    save_fn, driver="ESRI Shapefile", mode="w"
                )
            print(
                f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
            )

            dissolved_shapes[restriction] = shp_dissolved[["geometry"]]

        return dissolved_shapes

    def overlay_shapes_restriction(
        self,
        energy: str,
        restrictions: Optional[Union[str, List[str]]] = None,
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> Union[gpd.GeoSeries, Dict[str, gpd.GeoSeries]]:
        restrictions = convert_string_to_list(restrictions)
        if not restrictions:
            restrictions = ["exc", "res", "free"]
        self.validate_inputs(energy=energy, restrictions=restrictions)

        overlays = {}
        dissolved_shapes = self.dissolve_shp(
            energy,
            restrictions,
            save=True,
            plotter=False,
            silent=True,
            overwrite=overwrite_all,
            overwrite_all=overwrite_all,
        )
        texc = self.dissolve_texc(
            save=True,
            silent=True,
            overwrite=False,
            overwrite_all=False,
        )

        for restriction in restrictions:
            save_fn = f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_{restriction}_overlay.shp"
            plot_title = f"Overlayed shape for {energy} {restriction} in {self.region}"
            if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                shp = gpd.read_file(save_fn)
                if plotter:
                    self.quick_plot("shape", shp, plot_title)
                overlays[restriction] = shp
                continue

            # actually creating file from here
            start_time = time.perf_counter()

            if restriction == "exc":
                layers_dict = {
                    "exc": [
                        dissolved_shapes["exc"],
                        texc,
                    ],
                }
            elif restriction == "res":
                layers_dict = {
                    "res": [
                        dissolved_shapes["res"],
                        dissolved_shapes["exc"],
                        texc,
                    ],
                }
            elif restriction == "free":
                layers_dict = {
                    "free": [
                        dissolved_shapes["free"],
                        dissolved_shapes["exc"],
                        dissolved_shapes["res"],
                        texc,
                    ],
                }
            else:
                raise ValueError(f"Invalid restriction value: {restriction}")

            # overlay shapefiles
            overlay = layers_dict[restriction][0]
            for layer in layers_dict[restriction][1:]:
                overlay = overlay.overlay(layer, how="difference")
            if plotter:
                self.quick_plot("shape", overlay, plot_title)
            if save:
                check_existing_directory(save_fn)
                overlay.to_file(save_fn, driver="ESRI Shapefile", mode="w")
            print(
                f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
            )

            overlays[restriction] = overlay

        if len(overlays) == 1:
            return overlays[restriction[0]]
        return overlays

    def merge_full_restriction_map(
        self,
        energy: str,
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> gpd.GeoDataFrame:
        self.validate_inputs(energy=energy)
        save_fn = f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_merged_full.shp"
        check_existing_directory(save_fn)
        plot_title = f"Restriction map for {energy} in {self.region}"
        if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
            shp = gpd.read_file(save_fn)
            if plotter:
                self.quick_plot("shape", shp, plot_title, color_shape=True, texc=True)
            return shp

        # actually creating file from here
        start_time = time.perf_counter()
        restrictions = {
            "exc": "exc",
            "res": "res",
            "free": "free",
        }

        # Get all overlays at once
        overlays = self.overlay_shapes_restriction(
            energy,
            restrictions=list(restrictions.keys()),
            save=True,
            plotter=False,
            silent=True,
            overwrite=overwrite_all,
            overwrite_all=overwrite_all,
        )
        shp_list = []
        for restriction, status in restrictions.items():
            shp = overlays[restriction]
            shp["status"] = status  # type: ignore
            shp_list.append(shp)
        # Ensure the merged object is a GeoDataFrame, not a Series
        shp_restrictions_merged = gpd.GeoDataFrame(
            pd.concat(shp_list), geometry="geometry", crs=shp_list[0].crs
        )
        if plotter:
            self.quick_plot(
                "shape",
                shp_restrictions_merged,
                plot_title,
                color_shape=True,
                texc=True,
            )
        if save:
            shp_restrictions_merged.to_file(save_fn, driver="ESRI Shapefile", mode="w")
        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return shp_restrictions_merged

    def create_pv_centroids(
        self,
        energy: Literal["pv"] = "pv",
        restriction: Literal["free"] = "free",
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> Tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
        # error handling
        if energy != "pv":
            raise ValueError(f"Invalid value for energy: {energy}.\n\nExpected 'pv'")
        if restriction != "free":
            raise ValueError(
                f"Invalid value for restriction: {restriction}.\n\nExpected 'free'"
            )
        save_fn_centroid = f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_{restriction}_centroid.shp"
        save_fn_filtered = f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_{restriction}_filtered_centroids.shp"
        check_existing_directory(save_fn_filtered)

        if not overwrite_check(save_fn_filtered, silent, overwrite, overwrite_all):
            centroids = gpd.read_file(save_fn_centroid)
            filtered = gpd.read_file(save_fn_filtered)
            if plotter:
                self.quick_plot("shape", centroids, f"{energy} {restriction} centroids")
                self.quick_plot("shape", filtered, f"{energy} {restriction} filtered")
            return centroids, filtered

        # actually creating file from here
        start_time = time.perf_counter()
        # load shapefile
        shp = self.overlay_shapes_restriction(
            energy=energy,
            restrictions=restriction,
            save=True,
            plotter=False,
            silent=True,
            overwrite=overwrite_all,
            overwrite_all=overwrite_all,
        )
        # explode shapefile to get unique polygons again
        shp_exploded = shp.explode(index_parts=False).reset_index(drop=True)
        shp_exploded["area"] = shp_exploded.geometry.area

        # filter the polygons for area greater than 1ha (minimum size for one pv plant)
        shp_filtered = shp_exploded[shp_exploded["area"] > 10000].copy()
        shp_filtered["centroid"] = (
            shp_filtered.geometry.representative_point()
        )  # representative_point(): Always finds a point that lies within the polygon’s actual boundaries, avoiding holes.
        shp_filtered["lon_centroid"] = shp_filtered["centroid"].x
        shp_filtered["lat_centroid"] = shp_filtered["centroid"].y

        centroids_gdf = shp_filtered[["centroid"]].set_geometry("centroid")

        if plotter:
            self.quick_plot("shape", centroids_gdf, f"{energy} {restriction} centroids")
            self.quick_plot("shape", shp_filtered, f"{energy} {restriction} filtered")
        if save:
            check_existing_directory(save_fn_centroid)
            check_existing_directory(save_fn_filtered)
            shp_filtered = shp_filtered.drop(columns=["centroid"])
            centroids_gdf.to_file(save_fn_centroid, driver="ESRI Shapefile", mode="w")
            shp_filtered.to_file(save_fn_filtered, driver="ESRI Shapefile", mode="w")
        print(
            f"Done! Created file {save_fn_filtered.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return centroids_gdf, shp_filtered


ingo = CodeComplete(
    filepaths=filepaths_ingo,
    region="Ingolstadt",
    short="ingo",
    crs="EPSG:25832",
    crs_name="ETRS 1989 UTM Zone 32N",
    outpaths=outpaths_ingo,
)

lauspree = CodeComplete(
    filepaths=filepaths_lauspree,
    region="Lausitz-Spreewald",
    short="lauspree",
    crs="EPSG:25833",
    crs_name="ETRS 1989 UTM Zone 33N",
    outpaths=outpaths_lauspree,
)

# lauspree.comparison("wind")

# lauspree.plot(
#     input_data="raster",
#     energy="wind",
#     # restriction="merged",
#     # level="full",
#     # field="Natur- und Artenschutz",
#     # id_nr=69,
#     # match=True,
#     comparison=True,
#     # agreement="merged",
#     plot_wea_zones=False,
#     save=True,
#     language="en",
# )

# ingo.rasterize_shape_restrictions("wind", "1")
# ingo.rasterize_shape_restrictions("wind", "100")
# ingo.agreement("wind", True)
# ingo.agreement_single("wind", "exc")
# ingo.agreement_single("wind", "res")
# ingo.agreement_single("wind", "free")
# ingo.classify_raster_survey("wind")
# ingo.comparison("wind")

# ingo.plot(
#     input_data="raster",
#     energy="wind",
#     # restriction="merged",
#     # level="full",
#     # comparison=True,
#     # match=True,
#     save=True,
#     language="en",
# )

# ingo.plot_energy_comparison(
#     input_data="shape",
#     restriction="merged",
#     level="full",
#     region_title=False,
#     save=False,
#     language="de",
# )

lauspree.statistics_utils.boxplot_landscapes(
    region_to_compare=ingo,
    energy="pv",
    save=False,
    language="en",
    correction_method="fdr_bh",
    plot_type="grouped",
)
