# -*- coding: utf-8 -*-
"""
Created on Tue Jun 25 15:15:37 2024

@author: gresshlu
"""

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
import os
from typing import Dict, Optional, Set

plt.style.use("science")
sns.set_style("whitegrid", {"axes.grid": True})

from class_data import Data


class Cluster(Data):

    fontsizes_cluster: Dict[str, int] = {
        "title": 20,
        "suptitle": 22,
        "yticks": 15,
        "ylabel": 15,
        "legend": 15,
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
        self,
        language: str = "en",
        slice_name: str = "landscapes",
        linkage: str = "ward",
        save: bool = False,
    ) -> None:
        self.set_language(language)
        self.cluster_means()
        df_sliced_cluster = self.clustering(slice_name, linkage)

        n_clusters = df_sliced_cluster.index.get_level_values(1).unique().tolist()

        cluster_count = df_sliced_cluster.groupby(level=1).size()

        fig, ax = plt.subplots(
            nrows=1,
            ncols=len(n_clusters),
            figsize=((len(n_clusters) * 8), 6),
            sharey=True,
        )

        index_list = self.qmeans[0].index.tolist()
        wind_list = [k for k in index_list if "W" in k]
        palette = [
            self.color_wind if x in wind_list else self.color_pv
            for x in self.qmeans[0].index
        ]

        for cluster_id in n_clusters:

            sns.barplot(
                x=self.qmeans[cluster_id].index,
                y=self.qmeans[cluster_id].values,
                ax=ax[cluster_id],
                hue=self.qmeans[cluster_id].index,
                width=0.7,
                palette=palette,
                edgecolor="k",
                legend=False,
            )

            # add grid
            ax[cluster_id].grid(True, axis="y")

            # remove frame
            ax[cluster_id].spines["top"].set_visible(False)
            ax[cluster_id].spines["right"].set_visible(False)
            ax[cluster_id].spines["left"].set_visible(False)
            ax[cluster_id].spines["bottom"].set_visible(False)

            # Make x tick labels vertical
            plt.sca(ax[cluster_id])
            plt.xticks(rotation=45, ha="right", va="top")

            # ste y-tick range and labels
            ax[cluster_id].set_yticks(range(0, 120, 20))
            ax[cluster_id].set_yticklabels(
                range(0, 120, 20), size=self.fontsizes_cluster["yticks"]
            )
            ax[cluster_id].set_ylim(0, 100)
            ax[0].set_ylabel(
                "\n".join(
                    wrap(self.translations[self.language][self.label_set]["ylabel"], 40)
                ),
                size=self.fontsizes_cluster["ylabel"],
                labelpad=20,
            )
            ax[cluster_id].set_xlabel("")

            # Add title for both plots
            n_counts = cluster_count[cluster_id]
            cluster_name = cluster_id + 1

            translation_vars = {
                "cluster_name": cluster_name,
                "n_counts": n_counts,
                "samplesize": self.samplesize,
                "region": self.region,
            }

            ax[cluster_id].set_title(
                self.translate(self.label_set, "ax_title", **translation_vars),
                y=1.05,
                size=self.fontsizes_cluster["title"],
                pad=20,
            )
            self.translate
            # Increase the spacing between the bars
            ax[cluster_id].bar(
                range(1, 22),
                height=[0] * 21,
                width=0.5,
                color="black",
                edgecolor="black",
                linewidth=1,
            )

            # Add the horizontal red line and text annotation
            gmean_line = ax[cluster_id].axhline(
                y=self.gmeans[cluster_id],
                xmin=0.0455,
                xmax=0.953,
                color="k",
                linestyle="-",
                lw=3,
            )

            # Add the blue horizontal line for wind mean
            ax[cluster_id].hlines(
                y=self.wmeans[cluster_id],
                xmin=-0.5,
                xmax=10.5,
                colors="#E8441A",
                linestyles="--",
                lw=3,
            )

            # Add the orange horizontal line for pv mean
            ax[cluster_id].hlines(
                y=self.pvmeans[cluster_id],
                xmin=10.5,
                xmax=21.5,
                colors="#E8441A",
                linestyles=":",
                lw=3,
            )

        # Set the x tick labels
        for ax_, x_dict in zip(
            fig.axes,
            [
                (getattr(self, slice_name + "_cluster_labels_dict"))[language],
                (getattr(self, slice_name + "_cluster_labels_dict"))[language],
                (getattr(self, slice_name + "_cluster_labels_dict"))[language],
            ],
        ):
            ax_.set_xticks(range(0, (len(self.qmeans[0]))))
            ax_.set_xticklabels(
                [x_dict[tick] if tick in x_dict else "" for tick in ax_.get_xticks()],
                size=14,
            )

        # Create custom legend handles and labels
        blue_line_obj = Line2D(
            [],
            [],
            color="#E8441A",
            linestyle="--",
            lw=3,
            label=self.translations[self.language][self.label_set]["legend_2"],
        )
        yellow_line_obj = Line2D(
            [],
            [],
            color="#E8441A",
            linestyle=":",
            lw=3,
            label=self.translations[self.language][self.label_set]["legend_3"],
        )
        wind_bar_obj = mpl.patches.Patch(
            color=self.color_wind, lw=1, fill=True, label="Wind"
        )
        pv_bar_obj = mpl.patches.Patch(color=self.color_pv, lw=1, fill=True, label="PV")

        # Add the custom handles and labels to the legend
        handles, labels = ax[0].get_legend_handles_labels()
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
            loc="right",
            bbox_to_anchor=(1.125, 0.5),
            fontsize=self.fontsizes_cluster["legend"],
        )

        # Add title for the whole plot
        fig.suptitle(
            self.translate(self.label_set, "suptitle", **translation_vars),
            ha="center",
            size=self.fontsizes_cluster["suptitle"],
        )

        plt.tight_layout()

        # set save argument

        save_fn = f"plots/charts/cluster/{self.short}_cluster_{self.language}.png"
        directory = os.path.dirname(save_fn)
        if not os.path.exists(directory):
            os.makedirs(directory)
        if save:
            plt.savefig(save_fn, dpi=self.dpi)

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
