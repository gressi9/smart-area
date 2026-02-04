# modules/cluster.py

import string
import numpy as np
import pandas as pd
import matplotlib as mpl
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
import scipy.cluster.hierarchy as shc
from sklearn.cluster import AgglomerativeClustering
from sklearn.decomposition import PCA
from sklearn.impute import KNNImputer
from collections import Counter
from textwrap import wrap

from typing import Any, TYPE_CHECKING, List, Dict

if TYPE_CHECKING:
    from main import Main

# import custom utility functions
from core.utils import (
    validate_inputs,
)

# import custom data and variables
from plots.plotting_constants import (
    dpi,
    color_wind,
    color_pv,
    fontsizes_cluster,
)

from core.survey import mappings

from core.translations import translations


class Cluster:
    def __init__(self, main: "Main"):
        self.main = main

    @property
    def valid_clusters(self):
        return np.unique(self.clustering()).tolist()

    valid_linkage_methods: List[str] = [
        "single",
        "complete",
        "average",
        "centroid",
        "median",
        "ward",
        "weighted",
    ]

    def fill_missing_values(
        self,
        slice_name: str = "landscapes",
    ) -> np.ndarray:
        """Impute missing values in survey data using k-Nearest Neighbors.

        Extracts numeric columns from the specified survey data slice and fills missing
        values (NaN) using KNNImputer with 2 nearest neighbors and distance weighting.
        The imputation considers spatial relationships in the feature space to estimate
        missing responses based on similar respondents. This preprocessing step is
        essential before clustering to ensure all data points have complete feature vectors.

        Parameters
        ----------
        slice_name : str, optional
            Name of the predefined survey slice to process. Must be a valid key in
            mappings.SurveySlices.SLICES (e.g., "landscapes", "expansion", "siting").
            By default "landscapes".

        Returns
        -------
        np.ndarray
            2D numpy array with shape (n_samples, n_features) containing the numeric
            survey data with all missing values imputed. Each row represents a respondent,
            each column represents a survey question.

        Notes
        -----
        Uses sklearn's KNNImputer with n_neighbors=2 and weights="distance", giving
        closer neighbors higher influence on the imputed value. Distance weighting
        prevents bias from outliers.
        """
        df_sliced = self.main.data.slice_data(slice_name)

        # only use numeric columns in input df
        X = df_sliced._get_numeric_data()

        # filling in missing values using the k-Nearest Neighbors approach
        imputer = KNNImputer(n_neighbors=2, weights="distance")

        return imputer.fit_transform(X)

    def pca_analysis(
        self,
        slice_name: str = "landscapes",
    ) -> np.ndarray:
        """Perform Principal Component Analysis for dimensionality reduction to 2D.

        Reduces the high-dimensional survey data to 2 principal components using PCA,
        capturing the most significant variance patterns in the data. The transformed
        2D representation enables visualization of respondent relationships and cluster
        structure. Prints the cumulative explained variance ratio to indicate how much
        information is preserved in the 2-component representation. Uses a fixed random
        state for reproducible results.

        Parameters
        ----------
        slice_name : str, optional
            Name of the predefined survey slice to analyze. Must be a valid key in
            mappings.SurveySlices.SLICES (e.g., "landscapes", "expansion", "siting").
            By default "landscapes".

        Returns
        -------
        np.ndarray
            2D numpy array with shape (n_samples, 2) containing the transformed survey
            data in principal component space. Each row represents a respondent's position
            in the 2D PC space, where PC1 and PC2 capture the maximum variance.

        Notes
        -----
        Uses sklearn's PCA with n_components=2 and random_state=2 for reproducibility.
        The explained variance ratio indicates the proportion of total variance captured
        by the first two principal components.
        """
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
        """Visualize hierarchical clustering structure using a dendrogram plot.

        Creates and displays a dendrogram showing the hierarchical relationship between
        survey respondents based on Euclidean distance and the specified linkage method.
        The dendrogram's y-axis represents distances at which clusters merge, helping
        determine the optimal number of clusters by identifying large vertical gaps.
        Useful for visual assessment before setting the distance threshold for
        AgglomerativeClustering.

        Parameters
        ----------
        slice_name : str, optional
            Name of the predefined survey slice to cluster. Must be a valid key in
            mappings.SurveySlices.SLICES (e.g., "landscapes", "expansion", "siting").
            By default "landscapes".
        linkage : str, optional
            Hierarchical clustering linkage method. Must be one of: "single", "complete",
            "average", "centroid", "median", "ward", "weighted". Ward minimizes within-cluster
            variance and is suitable for balanced clusters. By default "ward".

        Raises
        ------
        ValueError
            If linkage is not a valid linkage method from valid_linkage_methods.

        Notes
        -----
        The plot displays Euclidean distances on the y-axis. Large vertical distances
        between merges suggest natural cluster boundaries. The x-axis shows individual
        respondents but tick labels are hidden for clarity.
        """
        validate_inputs(
            linkage,
            self.valid_linkage_methods,
            "linkage",
        )
        X = self.fill_missing_values(slice_name)

        # plot dendrogram for best number of clusters
        fig, ax = plt.subplots(figsize=(6, 4))
        shc.dendrogram(shc.linkage(X, method=linkage), ax=ax)
        ax.set_title(
            f"Cluster dendrogram using {linkage} linkage for {self.main.region}", pad=15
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
        """Perform hierarchical agglomerative clustering on survey data.

        Applies AgglomerativeClustering using Euclidean distance and a distance threshold
        to automatically determine the optimal number of clusters. Each respondent is
        assigned a cluster label (0, 1, 2, ...) based on their similarity in the survey
        response space. The threshold should be chosen based on dendrogram analysis,
        where large vertical gaps indicate natural cluster boundaries. Includes region-
        specific label swapping for Lausitz-Spreewald to ensure consistent cluster ordering.

        Parameters
        ----------
        slice_name : str, optional
            Name of the predefined survey slice to cluster. Must be a valid key in
            mappings.SurveySlices.SLICES (e.g., "landscapes", "expansion", "siting").
            By default "landscapes".
        linkage : str, optional
            Hierarchical clustering linkage method. Must be one of: "single", "complete",
            "average", "centroid", "median", "ward", "weighted". Ward minimizes within-cluster
            variance. By default "ward".
        threshold : int, optional
            Distance threshold for cluster formation. Clusters merge below this distance.
            Higher values produce fewer, larger clusters. Should be determined from
            dendrogram inspection. By default 600.
        printer : bool, optional
            If True, prints cluster label frequency distribution to the console.
            By default False.

        Returns
        -------
        List[int]
            List of cluster labels with length equal to number of respondents. Each
            element is an integer cluster ID (0, 1, 2, ...) indicating which cluster
            the corresponding respondent belongs to.

        Raises
        ------
        ValueError
            If linkage is not a valid linkage method from valid_linkage_methods.

        Notes
        -----
        For the "lauspree" region with 2 or fewer clusters, cluster labels are swapped
        (0↔1) to maintain consistent ordering across regions. This is a region-specific
        adjustment to ensure comparable cluster interpretations.
        """
        validate_inputs(
            linkage,
            self.valid_linkage_methods,
            "linkage",
        )
        X = self.fill_missing_values(slice_name)

        # fit model with best number of k from dendrogram
        cluster = AgglomerativeClustering(
            n_clusters=None,
            metric="euclidean",
            linkage=linkage,  # type: ignore
            distance_threshold=threshold,
        )  # adjust threshold based on the dendrogram plot
        cluster_model = cluster.fit_predict(X)
        cluster_labels = cluster_model.tolist()
        # swap list values for Lausitz-Spreewald so that order of cluster label values from 0 to 1 is correct
        if (
            self.main.short == "lauspree" and len(Counter(cluster_labels).keys()) <= 2
        ):  # only swap if number of clusters is <= 2
            cluster_labels = [1 if x == 0 else 0 for x in cluster_labels]

        if printer:
            print(
                f"Cluster labels for region {self.main.region}:\n{Counter(cluster_labels)}\n"
            )

        return cluster_labels

    def assign_clustering_to_df(
        self,
        slice_name: str = "landscapes",
        linkage: str = "ward",
        printer: bool = False,
    ) -> pd.DataFrame:
        """Add cluster labels as a hierarchical index level to the survey DataFrame.

        Performs hierarchical clustering on the specified survey slice and appends the
        resulting cluster labels as a second level in the DataFrame's MultiIndex. The
        resulting DataFrame has a two-level index (ID, cluster), enabling grouped
        analysis of survey responses by cluster membership. This structure facilitates
        cluster-specific statistics and comparisons.

        Parameters
        ----------
        slice_name : str, optional
            Name of the predefined survey slice to cluster. Must be a valid key in
            mappings.SurveySlices.SLICES (e.g., "landscapes", "expansion", "siting").
            By default "landscapes".
        linkage : str, optional
            Hierarchical clustering linkage method. Must be one of: "single", "complete",
            "average", "centroid", "median", "ward", "weighted". Ward minimizes within-cluster
            variance. By default "ward".
        printer : bool, optional
            If True, prints the number of clusters, cluster label distribution, and the
            resulting DataFrame with cluster assignments to the console. By default False.

        Returns
        -------
        pd.DataFrame
            Survey DataFrame with a MultiIndex (ID, cluster) where the cluster level
            indicates each respondent's cluster membership (0, 1, 2, ...). Contains all
            original survey question columns with the same data, now grouped by cluster.

        Raises
        ------
        ValueError
            If linkage is not a valid linkage method from valid_linkage_methods.

        Notes
        -----
        The MultiIndex structure enables operations like df.xs(cluster_id, level=1) to
        extract all respondents in a specific cluster, or df.groupby(level=1) to compute
        cluster-wise statistics.
        """
        validate_inputs(
            linkage,
            self.valid_linkage_methods,
            "linkage",
        )
        cluster_labels = self.clustering(slice_name, linkage)
        df_sliced_cluster = self.main.data.slice_data(slice_name)
        df_sliced_cluster = df_sliced_cluster.set_index(
            pd.Index(cluster_labels, name="cluster"), append=True
        )
        if printer:
            print(
                f"Number of clusters for region {self.main.region} = {1+np.amax(cluster_labels)}\n"
            )
            print(
                f"AgglomerativeClustering w/ {linkage} result for region {self.main.region}:\n{Counter(cluster_labels)}\n"
            )
            print(
                f"Updated dataframe with Cluster IDs for region {self.main.region}:\n{df_sliced_cluster}\n"
            )
        return df_sliced_cluster

    def reshape_cluster_to_long(self):
        """Transform clustered survey data from wide to long format by energy type.

        Converts the wide-format clustered DataFrame (where each landscape-energy question
        is a column) to long format with separate rows for each landscape-energy-cluster
        combination. Wind and PV questions are separated into distinct rows with an "energy"
        column indicator. Landscape codes are mapped to human-readable names. This tidy
        format is ideal for grouped plotting, faceted analysis, and energy-type comparisons
        within and across clusters.

        Returns
        -------
        pd.DataFrame
            Long-format DataFrame with columns ["ID", "cluster", "landscapes", "values",
            "energy"]. Each row represents one respondent's response to one landscape
            question for one energy type. The "energy" column contains "wind" or "pv",
            "landscapes" contains mapped landscape names from Landscapes.CODES, and
            "values" contains the survey response scores. Sorted by landscapes and energy.

        Notes
        -----
        The transformation process:
        1. Separates wind (W*) and PV (PV*) columns
        2. Melts each energy type separately with ID and cluster as id_vars
        3. Adds energy type indicators ("wind" or "pv")
        4. Concatenates both long-format dataframes
        5. Maps question codes to readable landscape names
        6. Sorts by landscape and energy for consistent ordering
        """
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
        df_long["landscapes"] = df_long["landscapes"].map(mappings.Landscapes.CODES)

        # Sort values
        df_long = df_long.sort_values(["landscapes", "energy"]).reset_index(drop=True)

        return df_long

    def get_cluster_ids(
        self,
        slice_name: str = "landscapes",
        linkage: str = "ward",
        printer: bool = False,
    ) -> Dict[str, List[Any]]:
        """Create a dictionary mapping cluster labels to lists of respondent IDs.

        Performs hierarchical clustering and returns a dictionary where each key is a
        cluster label (as string) and each value is the list of respondent IDs belonging
        to that cluster. Useful for identifying which specific respondents belong to
        each cluster, enabling targeted analysis, follow-up surveys, or cohort-specific
        reporting.

        Parameters
        ----------
        slice_name : str, optional
            Name of the predefined survey slice to cluster. Must be a valid key in
            mappings.SurveySlices.SLICES (e.g., "landscapes", "expansion", "siting").
            By default "landscapes".
        linkage : str, optional
            Hierarchical clustering linkage method. Must be one of: "single", "complete",
            "average", "centroid", "median", "ward", "weighted". Ward minimizes within-cluster
            variance. By default "ward".
        printer : bool, optional
            If True, prints the cluster ID dictionary to the console with region information.
            By default False.

        Returns
        -------
        Dict[str, List[Any]]
            Dictionary mapping cluster labels (as strings like "0", "1", "2") to lists
            of respondent IDs (as strings). Each key represents one cluster, and its
            value is the list of all respondent IDs in that cluster.

        Raises
        ------
        ValueError
            If linkage is not a valid linkage method from valid_linkage_methods.

        Notes
        -----
        Cluster labels are converted to strings for dictionary keys to ensure consistent
        key types. Respondent IDs are also converted to strings for uniformity.
        """
        validate_inputs(
            linkage,
            self.valid_linkage_methods,
            "linkage",
        )
        df_sliced_cluster = self.assign_clustering_to_df(slice_name, linkage)
        grouped_cluster = df_sliced_cluster.groupby(level=1)
        cluster_id_dict = {
            str(cluster_label): df.index.get_level_values(0).astype(str).tolist()
            for cluster_label, df in grouped_cluster
        }
        if printer:
            print(
                f"Cluster ID dictionary for region {self.main.region}:\n\n{cluster_id_dict}"
            )
        return cluster_id_dict

    def cluster_means(
        self,
        slice_name: str = "landscapes",
        linkage: str = "ward",
        printer: bool = False,
    ) -> dict[str, dict[int, float]]:
        """Calculate mean survey response values for each cluster.

        Computes cluster-level statistics including per-question means, grand means
        (average across all questions), and energy-specific means (wind and PV separately).
        Results are stored as instance attributes (self.qmeans, self.gmeans, self.wmeans,
        self.pvmeans) for use in plotting and analysis. These statistics characterize each
        cluster's response profile and enable comparisons across clusters and energy types.

        Parameters
        ----------
        slice_name : str, optional
            Name of the predefined survey slice to cluster and analyze. Must be a valid
            key in mappings.SurveySlices.SLICES (e.g., "landscapes", "expansion", "siting").
            By default "landscapes".
        linkage : str, optional
            Hierarchical clustering linkage method. Must be one of: "single", "complete",
            "average", "centroid", "median", "ward", "weighted". Ward minimizes within-cluster
            variance. By default "ward".
        printer : bool, optional
            If True, prints detailed statistics for each cluster including descriptive
            statistics, per-question means, grand mean, wind mean, and PV mean to the
            console. By default False.

        Returns
        -------
        dict[str, dict[int, float]]
            Dictionary with three keys: "gmeans", "wmeans", "pvmeans". Each value is a
            dict mapping cluster IDs (int) to mean values (float). "gmeans" contains the
            overall mean across all questions per cluster, "wmeans" contains wind-specific
            means, and "pvmeans" contains PV-specific means.

        Raises
        ------
        ValueError
            If linkage is not a valid linkage method from valid_linkage_methods.

        Notes
        -----
        Instance attributes set by this method:
        - self.qmeans: Dict mapping cluster_id to Series of per-question means
        - self.gmeans: Dict mapping cluster_id to grand mean (float)
        - self.wmeans: Dict mapping cluster_id to wind questions mean (float)
        - self.pvmeans: Dict mapping cluster_id to PV questions mean (float)

        Wind questions are identified by column names starting with "W", PV questions
        by names starting with "PV".
        """
        validate_inputs(
            linkage,
            self.valid_linkage_methods,
            "linkage",
        )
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
                    f"+++ Statistics for Cluster {cluster_id} in region {self.main.region} +++\n"
                )
                print(
                    f"Descriptive statistics for Cluster {cluster_id} in {self.main.region}:\n{numeric_data.describe()}\n"
                )
                print(
                    f"Question means for Cluster {cluster_id} in {self.main.region}:\n{self.qmeans[cluster_id]}\n"
                )
                print(
                    f"Grand mean for Cluster {cluster_id} in {self.main.region}:\n{self.gmeans[cluster_id]}\n"
                )
                print(
                    f"Wind grand mean for Cluster {cluster_id} in {self.main.region}:\n{self.wmeans[cluster_id]}\n"
                )
                print(
                    f"PV grand mean for Cluster {cluster_id} in {self.main.region}:\n{self.pvmeans[cluster_id]}\n"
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
        """Analyze the distribution of categorical values within each cluster.

        Computes value counts for a specified categorical column
        within each cluster and calculates each cluster's share of the total count for each category value.

        Parameters
        ----------
        column : str
            Name of the categorical column to analyze. Must be a valid column name from
            the survey data. Column must exist in valid_columns.
        slice_name : str, optional
            Name of the predefined survey slice to cluster. Must be a valid key in
            mappings.SurveySlices.SLICES (e.g., "landscapes", "expansion", "siting").
            By default "landscapes".
        linkage : str, optional
            Hierarchical clustering linkage method. Must be one of: "single", "complete",
            "average", "centroid", "median", "ward", "weighted". Ward minimizes within-cluster
            variance. By default "ward".
        printer : bool, optional
            If True, prints detailed output for each cluster including value counts and
            proportional shares to the console. By default False.

        Raises
        ------
        ValueError
            If column is not a valid column name from valid_columns.
        ValueError
            If linkage is not a valid linkage method from valid_linkage_methods.

        Notes
        -----
        The share values indicate what proportion of each category's total respondents
        belong to each cluster.
        """
        validate_inputs(
            column,
            self.main.data.valid_columns,
            "column",
        )
        validate_inputs(
            linkage,
            self.valid_linkage_methods,
            "linkage",
        )
        df_sliced_cluster = self.assign_clustering_to_df(slice_name, linkage)
        n_clusters = df_sliced_cluster.index.get_level_values(1).unique().tolist()

        for cluster_id in n_clusters:
            cluster_df = df_sliced_cluster.xs(
                cluster_id, level=1, axis=0, drop_level=False
            )

            cluster_value_count = cluster_df[column].value_counts()

            total_count = df_sliced_cluster[column].value_counts()

            share_values = cluster_value_count.divide(total_count)  # type: ignore
            if printer:
                print(f"CLUSTER {cluster_id}\n")
                print(
                    f"Counts by column '{column}' for Cluster {cluster_id} in {self.main.region}:\n{cluster_value_count}\n"
                )
                print(
                    f"Share of counts by column '{column}' for Cluster {cluster_id} in {self.main.region}:\n{share_values}\n"
                )
                print("----------------------------------------------------")

    def cluster_plot(
        self,
        other_region: "Main",
        language: str = "en",
        save: bool = False,
    ) -> None:
        """Create a comparative visualization of cluster preference profiles across two regions.

        Generates a 2×2 subplot figure comparing cluster-level landscape preferences between
        the current region and another region. Each subplot displays a bar chart of per-question
        mean responses for one cluster, with horizontal reference lines indicating grand mean,
        wind-specific mean, and PV-specific mean. Bars are color-coded by energy type (wind/PV).
        This visualization enables cross-regional comparison of preference patterns and cluster
        characteristics, helping identify similarities or differences in how respondents group
        across different study areas.

        Parameters
        ----------
        other_region : Main
            Another Main instance representing a different study region to compare against.
            Must have a `clusters` attribute (Cluster instance) and a `region` attribute
            (region name string). The method assumes both regions have exactly 2 clusters each.
        language : str, optional
            Language code for plot labels and legend text. Must be a valid key in the
            translations dictionary (e.g., "en" for English, "de" for German). By default "en".
        save : bool, optional
            If True, saves the figure to disk at the path specified by
            self.main.paths.plot_cluster_out(language). If False, only displays the plot
            without saving. By default False.

        Raises
        ------
        ValueError
            If language is not a valid language code in translations.
        """
        validate_inputs(
            language,
            list(translations.keys()),
            "language",
        )
        label_set = "cluster_plot"
        self.cluster_means()
        other_region.cluster.cluster_means()

        clusters = {
            self.main.region: self.assign_clustering_to_df(),
            other_region.region: other_region.cluster.assign_clustering_to_df(),
        }
        cluster_count = {
            self.main.region: clusters[self.main.region].groupby(level=1).size(),
            other_region.region: clusters[other_region.region].groupby(level=1).size(),
        }
        data = {
            self.main.region: self.qmeans,
            other_region.region: other_region.cluster.qmeans,
        }

        means = {
            self.main.region: self.cluster_means(),
            other_region.region: other_region.cluster.cluster_means(),
        }

        index_list = self.qmeans[0].index.tolist()
        wind_list = [k for k in index_list if "W" in k]
        palette = [
            color_wind if x in wind_list else color_pv for x in self.qmeans[0].index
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
                cluster = cluster.reindex(mappings.QuestionOrder.ALL)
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
                    fontsize=fontsizes_cluster["title"],
                    loc="left",
                )

                # Make x tick labels vertical
                plt.sca(axes[i, j])
                plt.xticks(rotation=45, ha="right", va="top")

                # Set y-tick range and labels
                axes[i, 0].set_yticks(range(0, 120, 20))
                axes[i, 0].set_yticklabels(
                    range(0, 120, 20), size=fontsizes_cluster["yticks"]
                )
                axes[i, 0].set_ylim(0, 100)
                axes[i, 0].set_ylabel(
                    "\n".join(
                        wrap(
                            self.main.translations[language][label_set]["ylabel"],  # type: ignore
                            40,
                        )
                    ),
                    size=fontsizes_cluster["ylabel"],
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
                x_dict = mappings.Landscapes.CLUSTER_LABELS[language]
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
                    label=translations[language][label_set]["legend_2"],
                )
                yellow_line_obj = Line2D(
                    [],
                    [],
                    color="#E8441A",
                    linestyle="-.",
                    lw=1.25,
                    label=translations[language][label_set]["legend_3"],
                )
                wind_bar_obj = mpl.patches.Patch(  # type: ignore
                    color=color_wind, lw=1, fill=True, label="Wind"
                )
                pv_bar_obj = mpl.patches.Patch(  # type: ignore
                    color=color_pv, lw=1, fill=True, label="PV"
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
                    translations[language][label_set]["legend_1"],
                    translations[language][label_set]["legend_2"],
                    translations[language][label_set]["legend_3"],
                ]

                fig.legend(
                    handles=handles,
                    labels=labels,
                    loc="lower center",
                    bbox_to_anchor=(0.5, -0.05),
                    ncols=len(handles),
                    fontsize=fontsizes_cluster["legend"],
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

        plt.tight_layout()

        save_fn = self.main.paths.plot_cluster_out(language=language)

        if save:
            plt.savefig(save_fn, dpi=dpi, bbox_inches="tight")
        plt.show()
