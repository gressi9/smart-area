# -*- coding: utf-8 -*-
"""
Created on Tue Jun 25 15:15:37 2024

@author: gresshlu
"""

import string
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.impute import KNNImputer
from sklearn.decomposition import PCA
import scipy.cluster.hierarchy as shc
from sklearn.cluster import AgglomerativeClustering
import seaborn as sns
from matplotlib.lines import Line2D
import matplotlib as mpl
import numpy as np
from textwrap import wrap
from collections import Counter
from typing import Dict, Optional, Set

sns.set_style("whitegrid", {"axes.grid": True})

from class_data import Data


class Cluster(Data):

    fontsizes_cluster: Dict[str, int] = {
        "title": 10,
        "suptitle": 11,
        "yticks": 9,
        "ylabel": 9,
        "legend": 9,
    }

    landscapes_cluster_labels_dict: Dict[int, str] = {
        "en": {
            0: "recreation",
            1: "aesthetic",
            2: "agriculture",
            3: "forest",
            4: "raw materials",
            5: "mobility",
            6: "cultural history",
            7: "settlement areas",
            8: "ecological services",
            9: "habitats",
            10: "water cycle",
            11: "recreation",
            12: "aesthetic",
            13: "agriculture",
            14: "forest",
            15: "raw materials",
            16: "mobility",
            17: "cultural history",
            18: "settlement areas",
            19: "ecological services",
            20: "habitats",
            21: "water cycle",
        },
        "de": {
            0: "Erholung",
            1: "Ästhetik",
            2: "Landwirtschaft",
            3: "Wald",
            4: "Rohstoffe",
            5: "Mobilität",
            6: "Kulturelles Erbe",
            7: "Siedlungsflächen",
            8: "Ökologische Leistungen",
            9: "Habitate",
            10: "Wasserkreislauf",
            11: "Erholung",
            12: "Ästhetik",
            13: "Landwirtschaft",
            14: "Wald",
            15: "Rohstoffe",
            16: "Mobilität",
            17: "Kulturelles Erbe",
            18: "Siedlungsflächen",
            19: "Ökologische Leistungen",
            20: "Habitate",
            21: "Wasserkreislauf",
        },
    }  # dictionary for coding the question variables to corresponding landscape services

    landscapes_cluster_labels_dict_codes: Dict[int, str] = {
        "en": {
            0: "RTL",
            1: "LAS",
            2: "AGR",
            3: "FOR",
            4: "RAW",
            5: "RES",
            6: "TIF",
            7: "HIS",
            8: "ECO",
            9: "PRO",
            10: "WAT",
            11: "RTL",
            12: "LAS",
            13: "AGR",
            14: "FOR",
            15: "RAW",
            16: "RES",
            17: "TIF",
            18: "HIS",
            19: "ECO",
            20: "PRO",
            21: "WAT",
        },
        "de": {
            0: "RTL",
            1: "LAS",
            2: "AGR",
            3: "FOR",
            4: "RAW",
            5: "RES",
            6: "TIF",
            7: "HIS",
            8: "ECO",
            9: "PRO",
            10: "WAT",
            11: "RTL",
            12: "LAS",
            13: "AGR",
            14: "FOR",
            15: "RAW",
            16: "RES",
            17: "TIF",
            18: "HIS",
            19: "ECO",
            20: "PRO",
            21: "WAT",
        },
    }

    valid_linkage_methods: Set[str] = {
        "single",
        "complete",
        "average",
        "centroid",
        "median",
        "ward",
        "weighted",
    }

    color_wind: str = "#1B58E9"  # blue color for wind
    color_pv: str = "#E9AC1A"  # orange color for pv

    label_set = "cluster"

    def __init__(
        self,
        filepaths: Dict[str, str],
        region: str,
        short: str,
        crs: str,
        outpaths: Dict[str, str],
        slices: Optional[Dict[str, np.ndarray]] = None,
    ):
        super().__init__(filepaths, region, short, crs, outpaths, slices=None)

    def fill_missing_values(self, slice_name: str = "landscapes") -> np.ndarray:
        df_sliced = self.slice_data(slice_name)

        # only use numeric columns in input df
        X = df_sliced._get_numeric_data()

        # filling in missing values using the k-Nearest Neighbors approach
        imputer = KNNImputer(n_neighbors=2, weights="distance")

        return imputer.fit_transform(X)

    def pca_analysis(self, slice_name: str = "landscapes") -> np.ndarray:
        X = self.fill_missing_values(slice_name)
        pca = PCA(n_components=2, random_state=2)
        X_pca = pca.fit_transform(X)

        print(
            "Explained Variance Ratio: "
            + str(pca.explained_variance_ratio_.cumsum()[1])
        )
        return X_pca

    def dendrogram(self, slice_name: str = "landscapes", linkage: str = "ward") -> None:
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
    ) -> pd.DataFrame:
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
        df_sliced_cluster = self.slice_data(slice_name)
        df_sliced_cluster = df_sliced_cluster.set_index(
            pd.Index(cluster_labels, name="Cluster"), append=True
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

    def get_cluster_ids(
        self,
        slice_name: str = "landscapes",
        linkage: str = "ward",
        printer: bool = False,
    ) -> Dict[int, str]:
        df_sliced_cluster = self.clustering(slice_name, linkage)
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
        df_sliced_cluster = self.clustering(slice_name, linkage)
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
        return {"gmeans": self.gmeans, "wmeans": self.wmeans, "pvmeans": self.pvmeans}

    def cluster_count_by_category(
        self,
        column: str,
        slice_name: str = "landscapes",
        linkage: str = "ward",
        printer: bool = False,
    ) -> None:
        df_sliced_cluster = self.clustering(slice_name, linkage)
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
        self, other_region=None, language: str = "en", save: bool = False
    ) -> None:
        self.set_language(language)
        other_region = lauspree if self.short == "ingo" else ingo
        self.cluster_means()
        other_region.cluster_means()

        clusters = {
            self.region: self.clustering(slice_name="landscapes", linkage="ward"),
            other_region.region: other_region.clustering(
                slice_name="landscapes", linkage="ward"
            ),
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
                            self.translations[self.language][self.label_set]["ylabel"],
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
                    label=self.translations[self.language][self.label_set]["legend_2"],
                )
                yellow_line_obj = Line2D(
                    [],
                    [],
                    color="#E8441A",
                    linestyle="-.",
                    lw=1.25,
                    label=self.translations[self.language][self.label_set]["legend_3"],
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
                    self.translations[self.language][self.label_set]["legend_1"],
                    self.translations[self.language][self.label_set]["legend_2"],
                    self.translations[self.language][self.label_set]["legend_3"],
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
            "Figure 5",
            x=0.00,
            y=0.98,
            ha="left",
            fontsize=self.fontsizes_cluster["suptitle"],
            weight="bold",
        )
        plt.tight_layout()

        save_fn = (
            f"X:/SmartArea/python/plots/charts/cluster/cluster_{self.language}.png"
        )
        self.check_existing_directory(save_fn)
        if save:
            plt.savefig(save_fn, dpi=self.dpi, bbox_inches="tight")
        plt.show()


filepaths_lauspree = {
    "lq_table": "X:/SmartArea/Tabellen/LQ_lauspree.xlsx",
    "shapes": "X:/SmartArea/Shapes/lauspree/*.shp",
    "csv": "X:/SmartArea/Tabellen/lauspree_complete.csv",
}
outpaths_lauspree = {
    "lq": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_lq/",
    "ls": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_ls/",
    "full": "X:/SmartArea/python/gis_export/lauspree/lq/",
}
lauspree = Cluster(
    filepaths=filepaths_lauspree,
    region="Lausitz-Spreewald",
    short="lauspree",
    crs="epsg:25833",
    outpaths=outpaths_lauspree,
)

filepaths_ingo = {
    "lq_table": "X:/SmartArea/Tabellen/LQ_ingo.xlsx",
    "shapes": "X:/SmartArea/Shapes/ingo/*.shp",
    "csv": "X:/SmartArea/Tabellen/ingo_complete.csv",
}
outpaths_ingo = {
    "lq": "X:/SmartArea/python/gis_export/ingo/lq/shapes_lq/",
    "ls": "X:/SmartArea/python/gis_export/ingo/lq/shapes_ls/",
    "full": "X:/SmartArea/python/gis_export/ingo/lq/",
}
ingo = Cluster(
    filepaths=filepaths_ingo,
    region="Ingolstadt",
    short="ingo",
    crs="epsg:25832",
    outpaths=outpaths_ingo,
)
