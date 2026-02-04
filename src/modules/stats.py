# modules/statistics.py

import itertools
import string
import time
import pandas as pd
import numpy as np
from matplotlib import pyplot as plt
from matplotlib import rcParams
import matplotlib.colors as mcolors
from matplotlib import ticker
from matplotlib.patches import Circle
import seaborn as sns
from scipy.stats import (
    mannwhitneyu,
    wilcoxon,
    friedmanchisquare,
    shapiro,
    pearsonr,
    spearmanr,
    kendalltau,
)
from statsmodels.stats.multitest import multipletests
from statannotations.Annotator import Annotator

from typing import Any, Literal, TYPE_CHECKING, Tuple

if TYPE_CHECKING:
    from src.main import Main

# import custom utility functions
from core.utils import (
    print_save_message,
    format_p,
    validate_inputs,
)

# import custom data and variables
from plots.plotting_constants import (
    dpi,
)

from core.survey import mappings

from core.translations import translations


class Statistics:
    def __init__(self, main: "Main"):
        self.main = main

    def correlation_tests(
        self,
        region_to_compare: "Main",
    ) -> None:
        """Perform correlation tests comparing landscape suitability ratings between two regions.

        Computes Pearson, Spearman, and Kendall correlation coefficients for mean suitability
        ratings across landscapes and energy types. Generates scatter plots with regression lines
        showing the relationships between regions.

        Parameters
        ----------
        region_to_compare : Main
            Another region instance to compare against the current region

        Raises
        ------
        ValueError
            If the regions are the same, raises an error.

        Returns
        -------
        None
        """

        if self.main.region == region_to_compare.region:
            raise ValueError("Cannot compare the same region to itself.")

        self_df = self.main.data.get_clean_data_landscapes(type="long")
        compare_df = region_to_compare.data.get_clean_data_landscapes(type="long")
        df = pd.concat([self_df, compare_df])
        df["landscapes"] = pd.Categorical(df["landscapes"])

        mean_ratings = (
            df.groupby(["energy", "landscapes", "region"])["values"]
            .mean()
            .unstack()  # puts regions in columns
            .dropna()  # drop landscapes not rated in both regions
        )

        for energy, subset in mean_ratings.groupby(level=0):  # energy is in index
            data = subset.droplevel(0)  # drop energy from index

            x = data[self.main.region]
            y = data[region_to_compare.region]

            # compute correlation measures
            r_pearson, p_pearson = pearsonr(x, y)
            r_spearman, p_spearman = spearmanr(x, y)
            r_kendall, p_kendall = kendalltau(x, y)

            plt.figure(figsize=(5, 4))
            sns.scatterplot(x=x, y=y)
            sns.regplot(x=x, y=y, scatter=False, color="gray")
            plt.title(
                f"{energy} – mean suitability per landscape\n{self.main.region} vs {region_to_compare.region}"
                + f"\n\nPearson r = {r_pearson:.2f} (p = {format_p(p_pearson)})"
                + f"\nSpearman ρ = {r_spearman:.2f} (p = {format_p(p_spearman)})"
                + f"\nKendall τ = {r_kendall:.2f} (p = {format_p(p_kendall)})"
            )

            plt.xlabel(f"{self.main.region} mean")
            plt.ylabel(f"{region_to_compare.region} mean")
            plt.tight_layout()
            plt.show()

            print(
                f"Correlation measure results for comparing means between {self.main.region} and {region_to_compare.region} and energy type {energy}:"
            )
            print(
                f"Pearson r = {r_pearson:.2f} (p = {format_p(p_pearson)})"
                + f"\nSpearman ρ = {r_spearman:.2f} (p = {format_p(p_spearman)})"
                + f"\nKendall τ = {r_kendall:.2f} (p = {format_p(p_kendall)})\n"
            )

    def mann_whitney_u_test(
        self,
        region_to_compare: "Main",
        energy: str,
        input_data: Literal["region", "cluster"] = "region",
        alternative: str = "two-sided",
        method: str = "asymptotic",
        apply_correction: bool = True,
        correction_method: str = "fdr_bh",
        save: bool = True,
        p_formatter: bool = True,
        printer: bool = False,
    ) -> Tuple[pd.DataFrame, Any]:
        """Perform Mann-Whitney U tests to compare landscape suitability ratings between groups.

        Conducts non-parametric Mann-Whitney U tests for each landscape service to compare
        suitability ratings between two regions or between clusters. Computes effect sizes (r),
        confidence intervals, and applies multiple testing correction. Results are optionally
        saved to an Excel file.

        Parameters
        ----------
        region_to_compare : Main
            Another region instance to compare against the current region (used when input_data="region")
        energy : str
            Energy type to analyze, either "wind" or "pv"
        input_data : Literal["region", "cluster"], optional
            Type of comparison - "region" compares between regions, "cluster" compares
            between clusters within the current region, by default "region"
        alternative : str, optional
            Defines the alternative hypothesis - "two-sided", "less", or "greater",
            by default "two-sided"
        method : str, optional
            Method for computing the p-value - "asymptotic" or "exact", by default "asymptotic"
        apply_correction : bool, optional
            Whether to apply multiple testing correction to p-values, by default True
        correction_method : str, optional
            Method for multiple testing correction (e.g., "fdr_bh", "bonferroni"),
            by default "fdr_bh"
        save : bool, optional
            Whether to save results to an Excel file, by default True
        p_formatter : bool, optional
            Whether to format p-values (e.g., "< .001" for very small values), by default True
        printer : bool, optional
            Whether to print APA-style test results to console, by default False

        Returns
        -------
        Tuple[pd.DataFrame, Any]
            A tuple containing:
            - DataFrame with test statistics, effect sizes, confidence intervals, and p-values
            - Array of corrected p-values

        Raises
        ------
        ValueError
            If energy type is invalid or input_data is not "region" or "cluster"
        """
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        validate_inputs(
            input_data,
            ["region", "cluster"],
            "input_data",
        )
        start_time = time.perf_counter()
        results = []

        # Combine and filter data based on input_data
        if input_data == "region":
            combined_df = pd.concat(
                [
                    self.main.data.get_clean_data_landscapes(type="long"),
                    region_to_compare.data.get_clean_data_landscapes(type="long"),
                ],
                ignore_index=True,
            )
            data = combined_df[combined_df["energy"] == energy]
            group_col = "region"
            group1, group2 = self.main.region, region_to_compare.region
        elif input_data == "cluster":
            data = self.main.cluster.reshape_cluster_to_long()
            data = data[data["energy"] == energy].copy()
            group_col = "cluster"
            group1, group2 = 0, 1
        else:
            raise ValueError("Invalid input_data. Expected 'region' or 'cluster'.")

        # Perform Mann-Whitney U test for each landscape
        for landscape in self.main.ls.valid_ls_survey:
            data0 = data[
                (data[group_col] == group1) & (data["landscapes"] == landscape)
            ]["values"].dropna()
            data1 = data[
                (data[group_col] == group2) & (data["landscapes"] == landscape)
            ]["values"].dropna()

            n1, n2 = len(data0), len(data1)

            if n1 == 0 or n2 == 0:
                continue

            stat, p = mannwhitneyu(data0, data1, alternative=alternative, method=method)

            # Compute z-score from U
            mean_U = n1 * n2 / 2
            std_U = np.sqrt(n1 * n2 * (n1 + n2 + 1) / 12)
            z = (stat - mean_U) / std_U

            # Compute effect size
            N = n1 + n2
            r = z / np.sqrt(N)

            # Normal-approx CI for r
            se_r = 1 / np.sqrt(N)
            ci_lower = r - 1.96 * se_r
            ci_upper = r + 1.96 * se_r

            results.append(
                (
                    landscape,
                    stat,
                    p,
                    r,
                    ci_lower,
                    ci_upper,
                    n1,
                    n2,
                    data0.mean(),
                    data0.median(),
                    data0.std(),
                    data1.mean(),
                    data1.median(),
                    data1.std(),
                )
            )

        # Unpack and correct p-values
        (
            cols,
            stats,
            pvals,
            rs,
            ci_lowers,
            ci_uppers,
            n1s,
            n2s,
            mean1s,
            median1s,
            sd1s,
            mean2s,
            median2s,
            sd2s,
        ) = zip(*results)

        if apply_correction:
            reject, pvals_corrected, _, alphacBonf = multipletests(
                pvals,
                alpha=0.05,
                method=correction_method,
                is_sorted=False,
            )
        else:
            pvals_corrected = pvals

        if printer:
            # APA-style output
            print(
                f"\n--- Mann–Whitney U tests per variable for {energy} and regions {self.main.region} & {region_to_compare.region} ---"
            )
            if apply_correction:
                print(f"\n--- correction by {correction_method} ---\n")
            for col, stat, p_corr in zip(cols, stats, pvals_corrected):
                print(f"{col}: U = {int(stat)}, p = {format_p(p_corr)}")
            if apply_correction:
                print(f"Rejection matrix: {reject}")
            if apply_correction and correction_method in ("bonferroni", "b", "bonf"):
                print(f"Corrected alpha for Bonferroni method: {alphacBonf}")

        # Create a single CI column as string: [lower, upper]
        ci_formatted = [
            (
                f"[{round(max(-1, cil), 3)}, {round(min(1, cih), 3)}]"
                if not (np.isnan(cil) or np.isnan(cih))
                else np.nan
            )
            for cil, cih in zip(ci_lowers, ci_uppers)
        ]

        # Create DataFrame from results
        results_df = pd.DataFrame(
            {
                "landscapes": cols,
                "energy": energy,
                "pair1": group1,
                "n1": n1s,
                "mean1": [round(m, 1) for m in mean1s],
                "median1": [int(round(m)) for m in median1s],
                "SD1": [round(s, 1) for s in sd1s],
                "pair2": group2,
                "n2": n2s,
                "mean2": [round(m, 1) for m in mean2s],
                "median2": [int(round(m)) for m in median2s],
                "SD2": [round(s, 1) for s in sd2s],
                "U-statistic": [f"{int(stat)}" for stat in stats],
                "effect size (r)": [
                    round(r, 3) if not np.isnan(r) else np.nan for r in rs
                ],
                "95% CI": ci_formatted,
                "p value": pvals_corrected,
            }
        )

        if p_formatter:
            results_df["p value"] = results_df["p value"].apply(format_p)

        save_fn = self.main.paths.mann_whitney_u_out(energy, input_data)

        if save:
            results_df.to_excel(save_fn, index=False)

        print_save_message(save_fn, start_time, save)

        return results_df, pvals_corrected

    def wilcoxon_test(
        self,
        correction_method: str = "fdr_bh",
        apply_correction: bool = True,
        p_formatter: bool = True,
        save: bool = False,
    ) -> Tuple[pd.DataFrame, Any]:
        """Perform paired Wilcoxon signed-rank tests comparing wind vs PV ratings for each landscape.

        Conducts non-parametric paired Wilcoxon tests to compare within-subject differences
        between wind and PV energy suitability ratings across landscape services. Computes
        effect sizes (r), confidence intervals, and applies multiple testing correction.
        Results are optionally saved to an Excel file.

        Parameters
        ----------
        correction_method : str, optional
            Method for multiple testing correction (e.g., "fdr_bh", "bonferroni"),
            by default "fdr_bh"
        apply_correction : bool, optional
            Whether to apply multiple testing correction to p-values, by default True
        p_formatter : bool, optional
            Whether to format p-values (e.g., "< .001" for very small values), by default True
        save : bool, optional
            Whether to save results to an Excel file, by default False

        Returns
        -------
        Tuple[pd.DataFrame, Any]
            A tuple containing:
            - DataFrame with test statistics, z-scores, effect sizes, confidence intervals, and p-values
            - Array of corrected p-values
        """
        start_time = time.perf_counter()
        # Load your dataset
        df = self.main.data.get_clean_data_landscapes(type="long")

        # Pivot to wide format: one row per ID + landscape, columns for wind and pv
        pivoted = df.pivot_table(
            index=["ID", "landscapes", "region"], columns="energy", values="values"
        ).reset_index()

        # Store results
        results = []

        # Loop through landscapes
        for landscape in self.main.ls.valid_ls_survey:
            subset = pivoted[pivoted["landscapes"] == landscape].dropna(
                subset=["wind", "pv"]
            )

            diff = subset["wind"] - subset["pv"]
            diff_nonzero = diff[diff != 0]  # Wilcoxon ignores zero-differences
            n = len(diff_nonzero)
            if n == 0:
                continue

            try:
                stat, p = wilcoxon(subset["wind"], subset["pv"])
                # If stat is a tuple (can happen in some scipy versions), extract the first element
                if isinstance(stat, tuple):
                    stat = stat[0]
                # Ensure stat is a float for arithmetic
                stat = float(stat)  # type: ignore

                # Compute z-score manually
                mean = n * (n + 1) / 4
                std = np.sqrt(n * (n + 1) * (2 * n + 1) / 24)
                z = (stat - mean) / std

                # Effect size
                r = z / np.sqrt(n)

                # Calculate 95% CI for effect size (r)
                ci_lower = r - 1.96 * (1 / np.sqrt(n))
                ci_upper = r + 1.96 * (1 / np.sqrt(n))

            except Exception:
                stat, p, z, r, ci_lower, ci_upper = (
                    np.nan,
                    np.nan,
                    np.nan,
                    np.nan,
                    np.nan,
                    np.nan,
                )

            results.append((landscape, stat, p, z, r, ci_lower, ci_upper, n))

        # Unpack and correct p-values
        landscapes, stats, pvals, zscores, effect_sizes, ci_lowers, ci_uppers, ns = zip(
            *results
        )

        if apply_correction:
            reject, pvals_corrected, _, alphacBonf = multipletests(
                pvals,
                alpha=0.05,
                method=correction_method,
                is_sorted=False,
            )
        else:
            pvals_corrected = pvals

        ci_formatted = [
            (
                f"[{round(max(-1, cil), 3)}, {round(min(1, cih), 3)}]"
                if not (np.isnan(cil) or np.isnan(cih))
                else np.nan
            )
            for cil, cih in zip(ci_lowers, ci_uppers)
        ]

        # Create DataFrame
        results_df = pd.DataFrame(
            {
                "landscape service": landscapes,
                "region": self.main.region,
                "n": ns,
                "statistic": [
                    f"{int(stat)}" if not np.isnan(stat) else np.nan for stat in stats
                ],
                "z score": [
                    round(z, 3) if not np.isnan(z) else np.nan for z in zscores
                ],
                "effect size (r)": [
                    round(r, 3) if not np.isnan(r) else np.nan for r in effect_sizes
                ],
                "95% CI": ci_formatted,
                "p value": pvals_corrected,
            }
        )

        if p_formatter:
            results_df["p value"] = results_df["p value"].apply(format_p)

        save_fn = self.main.paths.wilcoxon_out()

        if save:
            results_df.to_excel(save_fn, index=False)
        print_save_message(save_fn, start_time, save)

        return results_df, pvals_corrected

    def friedman_test(
        self,
        energy: str,
        correction_method: str = "fdr_bh",
        apply_correction: bool = True,
        full_matrix: bool = True,
        save: bool = False,
    ) -> pd.DataFrame:
        """Perform Friedman test and pairwise Wilcoxon tests with heatmap visualization.

        Conducts a non-parametric Friedman test to compare suitability ratings across all
        landscape services for a specific energy type. If significant differences are found,
        performs pairwise Wilcoxon signed-rank tests with multiple testing correction and
        generates a heatmap showing p-values and effect sizes.

        Parameters
        ----------
        energy : str
            Energy type to analyze, either "wind" or "pv"
        correction_method : str, optional
            Method for multiple testing correction (e.g., "fdr_bh", "bonferroni"),
            by default "fdr_bh"
        apply_correction : bool, optional
            Whether to apply multiple testing correction to pairwise p-values, by default True
        full_matrix : bool, optional
            Whether to display the full heatmap matrix (True) or only lower triangle (False),
            by default True
        save : bool, optional
            Whether to save results (Excel file and heatmap plot), by default False

        Returns
        -------
        pd.DataFrame
            DataFrame containing pairwise comparison results with columns: Region, Energy,
            Pair 1, Pair 2, n, W-statistic, z-score, Effect size (r), 95% CI, and p value.
            Returns empty DataFrame if Friedman test is not significant (p >= 0.05)
        """
        # Temporarily enable LaTeX rendering for this plot
        rcParams["text.usetex"] = True  # Turn on LaTeX rendering

        rcParams["font.family"] = (
            "sans-serif"  # Font family (e.g., 'serif', 'sans-serif')
        )
        rcParams["font.serif"] = ["DejaVu Sans"]  # Specific sans font

        df = self.main.data.get_clean_data_landscapes("long")

        # Filter for one region and one energy type
        subset = df[(df["region"] == self.main.region) & (df["energy"] == energy)]

        # Pivot: rows = ID, columns = landscape, values = ratings
        pivoted = subset.pivot_table(index="ID", columns="landscapes", values="values")

        # Drop rows with any missing values
        pivoted = pivoted.dropna()

        # run Friedman test
        stat, p = friedmanchisquare(*[pivoted[col] for col in pivoted.columns])

        print(f"Group tested: {self.main.region}, {energy}")
        print(f"Friedman statistic = {stat:.3f}, p = {format_p(p)}")

        if p < 0.05:
            print("\nPerforming pairwise Wilcoxon tests:")
            pairs = list(itertools.combinations(pivoted.columns, 2))

            # Store p-values for correction
            p_values = []
            pairwise_results = {}
            pairwise_results_df = []
            pairwise_effect_sizes = {}

            for pair in pairs:
                # Get the data for the pair of landscapes
                data1 = pivoted[pair[0]]
                data2 = pivoted[pair[1]]

                # Perform the Wilcoxon test
                stat, p = wilcoxon(data1, data2)
                # If stat is a tuple (can happen in some scipy versions), extract the first element
                if isinstance(stat, tuple):
                    stat = stat[0]
                # Ensure stat is a float for arithmetic
                stat = float(stat)  # type: ignore

                # Compute effect size r
                diff = data1 - data2
                diff_nonzero = diff[diff != 0]  # Wilcoxon ignores zero-differences
                n = len(diff_nonzero)
                if n == 0:
                    continue

                mean_rank = n * (n + 1) / 4
                std_rank = np.sqrt(n * (n + 1) * (2 * n + 1) / 24)
                z = (stat - mean_rank) / std_rank
                r = z / np.sqrt(n)

                # Compute CI for r (normal approx)
                se_r = 1 / np.sqrt(n)
                ci_lower = r - 1.96 * se_r
                ci_upper = r + 1.96 * se_r

                # Store p-value
                p_values.append(p)

                # Store the results for the heatmap (pair: p-value)
                pairwise_results[pair] = p
                pairwise_effect_sizes[pair] = r

                # Store the results
                pairwise_results_df.append(
                    {
                        "Region": self.main.region,
                        "Energy": energy,
                        "Pair 1": pair[0],
                        "Pair 2": pair[1],
                        "n": n,
                        "W-statistic": int(stat),
                        "z-score": round(z, 3),
                        "Effect size (r)": round(r, 3),
                        "95% CI": f"[{round(max(-1, ci_lower), 3)}, {round(min(1, ci_upper), 3)}]",
                        "p value": None,  # Filled after correction
                    }
                )

                # Print the uncorrected result
                print(f"Wilcoxon test between {pair[0]} and {pair[1]}:")
                print(f" n = {n}, Statistic = {stat:.3f}, p = {format_p(p)}")

            # Apply Benjamini-Hochberg correction if needed
            if apply_correction:
                print("\nApplying Benjamini-Hochberg correction:")
                reject, corrected_p_values, _, _ = multipletests(
                    p_values, method=correction_method
                )

                # Update the results with corrected p-values
                for idx, pair in enumerate(pairs):
                    corrected_p = corrected_p_values[idx]
                    pairwise_results[pair] = corrected_p
                    print(
                        f"  {pair[0]} vs {pair[1]}: corrected p = {format_p(corrected_p)}"
                    )

                    # Indicate whether the null hypothesis is rejected
                    if reject[idx]:
                        print("  Result is significant after correction.")
                    else:
                        print("  Result is not significant after correction.")

                # Update results with corrected p-values
                for i, result in enumerate(pairwise_results_df):
                    corrected_p = corrected_p_values[i]
                    result["p value"] = format_p(corrected_p)

                # Create a DataFrame from the results
                results_df = pd.DataFrame(pairwise_results_df)

            # Now create the heatmap matrix for the pairwise corrected p-values
            landscapes = pivoted.columns

            heatmap_matrix = np.full((len(landscapes), len(landscapes)), np.nan)
            effect_size_matrix = np.full((len(landscapes), len(landscapes)), np.nan)

            for i, landscape1 in enumerate(landscapes):
                for j, landscape2 in enumerate(landscapes):
                    if (
                        i < j
                    ):  # We only need to fill half of the matrix (upper triangle)
                        pair = (landscape1, landscape2)
                        corrected_p = pairwise_results.get(pair, np.nan)
                        effect_r = pairwise_effect_sizes.get(pair, np.nan)

                        heatmap_matrix[i, j] = corrected_p
                        heatmap_matrix[j, i] = corrected_p  # Symmetric matrix

                        effect_size_matrix[i, j] = effect_r
                        effect_size_matrix[j, i] = effect_r

            # Your thresholds and colors
            bounds = [0, 0.001, 0.01, 0.05, 1.0]  # thresholds for significant p values
            colors = [
                "#1f78b4",
                "#6baed6",
                "#a6cee3",
                "#d3d3d3",
            ]  # gradient colors (dark blue → light blue → gray)
            labels = ["***", "**", "*", "ns"]

            # Define a discrete colormap (you can adjust colors)
            cmap = mcolors.ListedColormap(colors)
            norm = mcolors.BoundaryNorm(bounds, cmap.N)

            # Create a mask for the lower triangle
            mask = np.triu(np.ones_like(heatmap_matrix, dtype=bool))

            # Create custom formatter for colorbar
            def clean_format(x, pos=None):
                """Format numbers without trailing zeros"""
                return f"{x:.3f}".lstrip("0").rstrip("0").rstrip(".") if x != 0 else "0"

            # Format values: remove leading zero and replace < .001 with "< .001"
            annot_data = np.full_like(heatmap_matrix, "", dtype=object)
            for i in range(heatmap_matrix.shape[0]):
                for j in range(heatmap_matrix.shape[1]):
                    val = heatmap_matrix[i, j]
                    if not np.isnan(val):
                        if val < 0.001:
                            annot_data[i, j] = r"\textless{} .001"
                        else:
                            annot_data[i, j] = (
                                f"{val:.3f}".lstrip("0").rstrip("0").rstrip(".")
                            )
                    else:
                        annot_data[i, j] = ""

            # Create a heatmap
            plt.figure(figsize=(10, 8))
            sns.set_style("white")
            ax = sns.heatmap(
                heatmap_matrix,
                annot=annot_data,
                cmap=cmap,
                norm=norm,
                xticklabels=list(landscapes),
                yticklabels=list(landscapes),
                cbar_kws={
                    "label": "p value",
                    "ticks": bounds,
                    "format": ticker.FuncFormatter(clean_format),  # Clean formatting
                },
                fmt="",
                mask=None if full_matrix else mask,
            )

            max_r = np.nanmax(np.abs(effect_size_matrix))  # Für Skalierung
            min_circle_size = 50
            max_circle_size = 800
            circle_color = "#585858"
            circle_alpha = 0.5

            for i in range(len(landscapes)):
                for j in range(len(landscapes)):
                    # Draw circles only where heatmap cells are visible
                    if (full_matrix and i != j) or (not full_matrix and i > j):
                        r_val = effect_size_matrix[i, j]
                        if not np.isnan(r_val):
                            # Skaliere Kreisgröße proportional zu |r|
                            abs_r = abs(r_val)
                            size = min_circle_size + (abs_r / max_r) * (
                                max_circle_size - min_circle_size
                            )

                            # Use black for better visibility against cell background
                            color = circle_color
                            alpha = circle_alpha

                            # Zeichne Kreis
                            circle = Circle(
                                (j + 0.5, i + 0.5),
                                radius=np.sqrt(size) / 80,
                                color=color,
                                alpha=alpha,
                                ec=circle_color,
                                linewidth=0.5,
                            )
                            ax.add_patch(circle)

            # Get the colorbar
            colorbar = ax.collections[0].colorbar

            # Calculate positions for asterisks (middle of each segment)
            midpoints = [
                (bounds[i] + bounds[i + 1]) / 2 for i in range(len(bounds) - 1)
            ]

            # Add asterisks as right-side labels
            if colorbar is not None and hasattr(colorbar, "ax"):
                cbar_ax = colorbar.ax
                for midpoint, label in zip(midpoints, labels):
                    cbar_ax.text(
                        1.25,
                        midpoint,
                        label,
                        ha="left",
                        va="center",
                        transform=cbar_ax.transData,
                    )

            legend_sizes = [0.1, 0.3, 0.5, 0.7]
            legend_elements = []
            for r_example in legend_sizes:
                size = min_circle_size + (r_example / max_r) * (
                    max_circle_size - min_circle_size
                )
                legend_elements.append(
                    plt.scatter(
                        [],
                        [],
                        s=size,
                        c="gray",
                        alpha=circle_alpha,
                        ec=circle_color,
                        linewidth=0.5,
                        label=rf"$|r|$ = {r_example:.1f}",
                    )
                )

            leg = ax.legend(
                handles=legend_elements,
                title=r"Effect size $|r|$",
                loc="center left",
                bbox_to_anchor=(1.25, 0.5),
                frameon=False,
                labelspacing=1.85,
            )

            plt.title(
                f"Pairwise Wilcoxon Test - Corrected p-values and effect sizes ({self.main.region}, {energy})",
                pad=10,
            )

            excel_fp = self.main.paths.friedman_out(energy)
            plot_fp = self.main.paths.plot_heatmap_out(energy=energy)

            if save:
                results_df.to_excel(excel_fp, index=False)
                plt.savefig(plot_fp, dpi=dpi, bbox_inches="tight")

            plt.show()

            # Turn off LaTeX rendering for the rest of the script
            rcParams["text.usetex"] = False  # Turn off LaTeX rendering

            return results_df
        else:
            print("No significant differences found; no pairwise tests performed.")
            rcParams["text.usetex"] = False  # Turn off LaTeX rendering
            return pd.DataFrame()

    def shapiro_test(self) -> pd.DataFrame:
        """Perform Shapiro-Wilk tests for normality on each landscape service.

        Conducts Shapiro-Wilk tests to assess whether the suitability ratings for each
        landscape service follow a normal distribution. This test is useful for determining
        whether parametric or non-parametric statistical tests should be used for analysis.

        Returns
        -------
        pd.DataFrame
            DataFrame with columns: test (test name), landscape (landscape service code),
            region (region identifier), w-statistic (Shapiro-Wilk test statistic), and
            p-value (formatted significance value)
        """
        results = []
        df = self.main.data.get_clean_data_landscapes("wide")
        for col in df.columns:
            data = df[col]
            w, p_value = shapiro(data.dropna())
            results.append(
                {
                    "test": "Shapiro-Wilk",
                    "landscape": col,
                    "region": self.main.short,
                    "w-statistic": w,
                    "p-value": format_p(p_value),
                }
            )

        return pd.DataFrame(results)

    def boxplot_landscapes(
        self,
        region_to_compare: "Main",
        energy: str,
        correction_method: str = "fdr_bh",
        fig_nr: int = 1,
        language: str = "en",
        save: bool = False,
        plot_type: str = "single",
        input_data: Literal["region", "cluster"] = "region",
        custom_inputs: bool = True,
        apply_correction: bool = True,
        verbose: int = 0,
        plot_title: bool = False,
    ) -> None:
        """Generate boxplots comparing landscape suitability ratings across regions or clusters.

        Creates publication-quality boxplots showing landscape service suitability ratings
        with optional statistical annotations. Supports two plot types: 'single' creates a
        2x2 grid comparing wind and PV across two regions, while 'grouped' creates grouped
        boxplots with significance indicators from Mann-Whitney U tests.

        Parameters
        ----------
        region_to_compare : "Main"
            Another region instance to compare against the current region
        energy : str
            Energy type to analyze, either "wind" or "pv"
        correction_method : str, optional
            Method for multiple testing correction (e.g., "fdr_bh", "bonferroni"), by default "fdr_bh"
        fig_nr : int, optional
            Figure number to display in the plot title, by default 1
        language : str, optional
            Language code for plot labels and annotations ("en" for English, "de" for German), by default "en"
        save : bool, optional
            Whether to save the plot to a file, by default False
        plot_type : str, optional
            Type of plot - "single" for 2x2 grid or "grouped" for grouped boxplots with
            statistical annotations, by default "single"
        input_data : Literal["region", "cluster"], optional
            Data grouping - "region" compares between regions, "cluster" compares between
            clusters within the current region, by default "region"
        custom_inputs : bool, optional
            Whether to use custom pre-computed p-values (True) or compute them via the
            Annotator class (False), by default True
        apply_correction : bool, optional
            Whether to apply multiple testing correction to p-values, by default True
        verbose : int, optional
            Verbosity level for statistical annotations (0=quiet, higher=more output),
            by default 0
        plot_title : bool, optional
            Whether to display a descriptive title on the plot, by default False

        Returns
        -------
        None
            Displays the plot(s) and optionally saves them to file
        """
        # Boxplot customization options
        boxprops = dict(color="black", linewidth=1)
        whiskerprops = dict(color="black", linestyle="--", linewidth=1)
        capprops = dict(color="black", linewidth=1)
        medianprops = dict(color="black", linewidth=1)
        flierprops = dict(marker="o", color="black", markersize=6, alpha=0.8)
        meanprops = dict(
            marker="d",
            markeredgecolor="#A9A9A9",
            markerfacecolor="#A9A9A9",
            markersize=6,
        )
        patch_artist = False

        # define correct landscape order(RES moved to before TIF)
        landscapes_order = self.main.ls.valid_ls_survey

        if plot_type == "single":
            # Fetch data for both regions
            data = {
                self.main.region: self.main.data.get_clean_data_landscapes(type="wide"),
                region_to_compare.region: region_to_compare.data.get_clean_data_landscapes(
                    type="wide"
                ),
            }

            # Initialize plot
            fig, axes = plt.subplots(2, 2, figsize=(12, 6), sharex=False, sharey=True)

            # Adjust spacing between rows
            plt.subplots_adjust(hspace=5)

            # Letter enumeration for titles
            titles = iter(string.ascii_uppercase)
            title_pad = 6
            fontsize = 12
            tick_fontsize = 10

            # Iterate over the data and plot
            for i, (region_name, df) in enumerate(data.items()):
                # Separate into wind and PV data
                df_wind = df.loc[:, df.columns.str.startswith("W")]
                df_pv = df.loc[:, df.columns.str.startswith("PV")]

                df_wind = df_wind.loc[:, mappings.QuestionOrder.WIND]
                df_pv = df_pv.loc[:, mappings.QuestionOrder.PV]

                # Plot wind data
                axes[i, 0].boxplot(
                    df_wind.dropna().values,
                    tick_labels=self.main.ls.valid_ls_survey,
                    patch_artist=patch_artist,
                    boxprops=boxprops,
                    whiskerprops=whiskerprops,
                    capprops=capprops,
                    medianprops=medianprops,
                    flierprops=flierprops,
                    showmeans=True,
                    meanline=False,
                    meanprops=meanprops,
                )

                # Turn off the grid
                axes[i, 0].grid(False)

                # Ensure spines are visible
                for spine in axes[i, 0].spines.values():
                    spine.set_visible(True)
                    spine.set_edgecolor("black")

                axes[i, 0].set_title(
                    rf"$\mathbf{{{next(titles)}\ }}$" + f"{region_name} - Wind",
                    pad=title_pad,
                    fontsize=fontsize,
                    loc="left",
                    color="black",
                )
                axes[i, 0].tick_params(
                    axis="x", labelsize=tick_fontsize, direction="in"
                )
                axes[i, 0].tick_params(
                    axis="y", labelsize=tick_fontsize, direction="in"
                )
                axes[i, 0].set_ylabel(
                    translations[language]["boxplot"]["ylabel"],
                    fontsize=tick_fontsize,
                    color="black",
                )

                # Plot PV data
                axes[i, 1].boxplot(
                    df_pv.dropna().values,
                    tick_labels=self.main.ls.valid_ls_survey,
                    patch_artist=patch_artist,
                    boxprops=boxprops,
                    whiskerprops=whiskerprops,
                    capprops=capprops,
                    medianprops=medianprops,
                    flierprops=flierprops,
                    showmeans=True,
                    meanline=False,
                    meanprops=meanprops,
                )
                # Turn off the grid
                axes[i, 1].grid(False)

                # Ensure spines are visible
                for spine in axes[i, 1].spines.values():
                    spine.set_visible(True)
                    spine.set_edgecolor("black")

                axes[i, 1].set_title(
                    rf"$\mathbf{{{next(titles)}\ }}$" + f"{region_name} - PV",
                    pad=title_pad,
                    fontsize=fontsize,
                    loc="left",
                    color="black",
                )
                axes[i, 1].tick_params(
                    axis="x", labelsize=tick_fontsize, direction="in"
                )
                axes[i, 1].tick_params(
                    axis="y", labelsize=tick_fontsize, direction="in"
                )

                axes[i, 0].tick_params(
                    axis="x", length=0
                )  # Remove x-tick marks from the first subplot
                axes[i, 1].tick_params(
                    axis="x", length=0
                )  # Remove x-tick marks from the second subplot

                # Ensure the x-tick labels are not bold
                for ax in axes.flat:
                    for label in ax.get_xticklabels():
                        label.set_fontweight("normal")

            # Adjust layout
            plt.tight_layout()

            save_fn = self.main.paths.plot_boxplot_single_out(language)
            if save:
                plt.savefig(save_fn, dpi=dpi, bbox_inches="tight")
            plt.show()

        if plot_type == "grouped":
            # Temporarily enable LaTeX rendering for this plot
            rcParams["text.usetex"] = True  # Turn on LaTeX rendering

            rcParams["font.family"] = (
                "sans-serif"  # Font family (e.g., 'serif', 'sans-serif')
            )
            rcParams["font.serif"] = ["DejaVu Sans"]  # Specific sans font

            title_pad = 6
            fontsize = 14
            tick_fontsize = 12

            if input_data == "region":
                combined_df = pd.concat(
                    [
                        self.main.data.get_clean_data_landscapes(type="long"),
                        region_to_compare.data.get_clean_data_landscapes(type="long"),
                    ],
                    ignore_index=True,
                )

                # Filter for specific energy data
                data = combined_df[combined_df["energy"] == energy].dropna(
                    subset=["values"]
                )

                # define pairs for statistical tests
                pairs = {
                    "pair1": self.main.region,
                    "pair2": region_to_compare.region,
                }

            if input_data == "cluster":
                data = self.main.cluster.reshape_cluster_to_long()
                data = data[data["energy"] == energy].dropna(subset=["values"])

                # define pairs for statistical tests
                pairs = {
                    "pair1": 0,
                    "pair2": 1,
                }

            # set figure size
            plt.figure(figsize=(12, 6))

            ax = sns.boxplot(
                x="landscapes",
                y="values",
                hue=input_data,
                data=data,
                palette="Paired" if input_data == "region" else "Pastel2",
                showmeans=True,
                fliersize=5,
                whis=1.5,
                saturation=0.75,
                dodge=True,
                gap=0.2,
                linecolor="black",
                linewidth=1,
                whiskerprops=whiskerprops,
                capprops=capprops,
                flierprops=flierprops,
                medianprops=medianprops,
                meanprops=meanprops,
                order=landscapes_order,
            )

            # set y and x labels
            plt.ylabel(
                self.main.translations[language]["boxplot"]["ylabel"],  # type: ignore
                fontsize=tick_fontsize,
                color="black",
            )
            plt.xlabel("")

            # Set tick label font sizes
            plt.xticks(fontsize=tick_fontsize, color="black")
            plt.yticks(fontsize=tick_fontsize, color="black")

            # Set frame color to black
            ax = plt.gca()  # Get the current axis
            for spine in ax.spines.values():
                spine.set_edgecolor("black")  # Set frame color to black

            # turn off the grid
            plt.grid(False)

            # Add annotations on the y-axis
            plt.annotate(
                translations[language]["boxplot"][
                    "low"
                ],  # Text to display # type: ignore
                xy=(0, 0),  # Position of the annotation (x, y)
                xytext=(-55, -18),  # Offset for the text
                textcoords="offset points",  # Use offset points for positioning
                fontsize=tick_fontsize,  # Font size
                color="black",  # Text color
                ha="right",  # Horizontal alignment
                va="center",  # Vertical alignment
            )

            plt.annotate(
                translations[language]["boxplot"][
                    "high"
                ],  # Text to display # type: ignore
                xy=(0, 100),  # Position of the annotation (x, y)
                xytext=(-55, 40),  # Offset for the text
                textcoords="offset points",  # Use offset points for positioning
                fontsize=tick_fontsize,  # Font size
                color="black",  # Text color
                ha="right",  # Horizontal alignment
                va="center",  # Vertical alignment
            )

            # Define groups for landscape services
            landscape_groups = {
                self.main.translations[language]["boxplot"]["ALQ"]: ["RTL", "LAS"],  # type: ignore
                self.main.translations[language]["boxplot"]["SELQ"]: [  # type: ignore
                    "AGR",
                    "FOR",
                    "RAW",
                    "RES",
                    "TIF",
                    "HIS",
                ],
                self.main.translations[language]["boxplot"]["ELQ"]: [  # type: ignore
                    "ECO",
                    "PRO",
                    "WAT",
                ],
            }

            # Get the current axis
            ax = plt.gca()

            # Add a single label for each group
            for group, landscapes in landscape_groups.items():
                # Get the x-tick positions for the landscapes in this group
                xticks = [
                    xtick
                    for xtick, label in zip(ax.get_xticks(), ax.get_xticklabels())
                    if label.get_text() in landscapes
                ]
                if xticks:
                    # Calculate the midpoint of the x-tick positions
                    midpoint = sum(xticks) / len(xticks)
                    # Add the group label at the midpoint
                    ax.text(
                        midpoint,  # x-coordinate (midpoint of the group)
                        -0.225,  # y-coordinate (below the x-axis, adjust as needed)
                        group,  # Text to display # type: ignore
                        fontsize=12,  # Font size
                        color="black",  # Text color
                        ha="center",  # Horizontal alignment
                        va="top",  # Vertical alignment
                        transform=ax.get_xaxis_transform(),  # Transform to align with x-axis
                    )

            # Add vertical lines to divide the groups
            group_boundaries = []
            for landscapes in landscape_groups.values():
                # Get the last x-tick position of each group
                xticks = [
                    xtick
                    for xtick, label in zip(ax.get_xticks(), ax.get_xticklabels())
                    if label.get_text() in landscapes
                ]
                if xticks:
                    group_boundaries.append(max(xticks))

            # Draw vertical lines at the boundaries
            for boundary in group_boundaries[:-1]:  # Exclude the last boundary
                ax.axvline(
                    x=boundary + 0.5,  # Add 0.5 to place the line between groups
                    ymax=0,
                    ymin=-0.169,  # length of line below plot
                    color="black",  # Line color
                    linewidth=1,  # Line width
                    clip_on=False,  # extend line outwards of plot and dont clip it
                )

            # Adjust layout to make space for group labels
            plt.subplots_adjust(bottom=0.3)

            # define pairs for statistical comparison and adding significance indicators in the plot
            pairs_to_compare = [
                (("RTL", pairs["pair1"]), ("RTL", pairs["pair2"])),
                (("LAS", pairs["pair1"]), ("LAS", pairs["pair2"])),
                (("AGR", pairs["pair1"]), ("AGR", pairs["pair2"])),
                (("FOR", pairs["pair1"]), ("FOR", pairs["pair2"])),
                (("RAW", pairs["pair1"]), ("RAW", pairs["pair2"])),
                (("RES", pairs["pair1"]), ("RES", pairs["pair2"])),
                (("TIF", pairs["pair1"]), ("TIF", pairs["pair2"])),
                (("HIS", pairs["pair1"]), ("HIS", pairs["pair2"])),
                (("ECO", pairs["pair1"]), ("ECO", pairs["pair2"])),
                (("PRO", pairs["pair1"]), ("PRO", pairs["pair2"])),
                (("WAT", pairs["pair1"]), ("WAT", pairs["pair2"])),
            ]

            if custom_inputs:
                _, pvals = self.mann_whitney_u_test(
                    region_to_compare,
                    energy,
                    input_data,
                    correction_method=correction_method,
                )
                annot = Annotator(
                    ax,
                    pairs_to_compare,
                    data=data,
                    x="landscapes",
                    y="values",
                    hue=input_data,
                    order=self.main.ls.valid_ls_survey,
                )
                annot.configure(
                    verbose=verbose,
                    pvalue_thresholds=[
                        [0.001, "***"],
                        [0.01, "**"],
                        [0.05, "*"],
                        [1, "ns"],
                    ],
                )
                annot.set_pvalues(pvalues=pvals)
                annot.annotate()
            else:
                annot = Annotator(
                    ax,
                    pairs_to_compare,
                    data=data,
                    x="landscapes",
                    y="values",
                    hue=input_data,
                    order=self.main.ls.valid_ls_survey,
                )
                annot.configure(
                    test="Mann-Whitney",
                    comparisons_correction=(
                        correction_method if apply_correction else None
                    ),
                    correction_format="replace",
                    text_format="star",
                    loc="inside",
                    verbose=verbose,
                    pvalue_thresholds=[
                        [0.001, "***"],
                        [0.01, "**"],
                        [0.05, "*"],
                        [1, "ns"],
                    ],
                )
                _, test_results = annot.apply_and_annotate()

                # pvals = [result.data.pvalue for result in test_results]

            # Re-order pivot_counts according to actual x-axis labels in the plot
            tick_labels = [tick.get_text() for tick in ax.get_xticklabels()]

            # Recreate the x_labels in the correct order
            x_labels = []
            for landscape in tick_labels:
                pivot_counts = (
                    data.groupby(["region", "landscapes", "energy"])["values"]  # type: ignore
                    .count()
                    .reset_index()
                    .pivot_table(
                        index=["landscapes"],
                        columns=["region"],
                        values="values",
                        fill_value=0,
                    )
                )
                count1 = int(pivot_counts.loc[landscape, pairs["pair1"]])  # type: ignore
                count2 = int(pivot_counts.loc[landscape, pairs["pair2"]])  # type: ignore

                label = (
                    f"{landscape}\n"
                    r"\fontsize{10}{10}\selectfont $n_1 = " + str(count1) + r"$"
                    f"\n"
                    r"\fontsize{10}{10}\selectfont $n_2 = " + str(count2) + r"$"
                )
                x_labels.append(label)

            # Set the labels in the order of the current x-ticks
            ax.set_xticklabels(
                x_labels, rotation=0, ha="center", fontsize=tick_fontsize
            )

            # Calculate sample sizes for the legend
            legend_sample_sizes = data.groupby(input_data)["ID"].nunique()  # type: ignore

            # Get handles and labels from the plot
            handles, labels = ax.get_legend_handles_labels()

            # Filter out the "mean" marker
            filtered = [(h, l) for h, l in zip(handles, labels) if l.lower() != "mean"]

            # Get sample sizes by matching labels (case-insensitive if nötig)
            legend_labels = []
            final_handles = []

            cluster_names = {
                0: translations[language]["boxplot"]["Cluster 0"],
                1: translations[language]["boxplot"]["Cluster 1"],
            }
            # Initialize a counter for ascending subscript numbers
            subscript_counter = 1

            for handle, label in filtered:
                label = int(label) if input_data == "cluster" else label
                try:
                    size = legend_sample_sizes[label]
                except KeyError:
                    # Try case-insensitive fallback
                    matching_label = next(
                        (idx for idx in legend_sample_sizes.index if idx == label),
                        None,
                    )
                    if matching_label:
                        size = legend_sample_sizes[matching_label]
                    else:
                        size = "?"
                legend_labels.append(
                    rf"{label} (N$_{{{subscript_counter}}}$ = {size})"
                    if input_data == "region"
                    else f"{cluster_names[label]} (N$_{{{subscript_counter}}}$ = {size})"
                )

                # Increment the counter
                subscript_counter += 1

                final_handles.append(handle)

            # Add the legend to the top-left corner
            plt.legend(
                handles=final_handles,
                labels=legend_labels,
                loc="upper left",  # Position the legend in the top-left corner
                frameon=False,  # Remove the frame around the legend
                fontsize=12,  # Adjust font size if needed
                title=None,  # Remove the title
                ncols=2,
                bbox_to_anchor=(-0.015, 1.12),  # Adjust position relative to the figure
            )

            # Add annotations on the y-axis
            plt.text(
                s=(
                    rf"\textit{{{energy}}}"
                    if input_data == "region"
                    else rf"\textit{{{self.main.region}, {energy}}}"
                ),  # Text to display
                x=10.85,  # Position of the annotation (x, y)
                y=124.5,  # Position of the annotation (x, y)
                fontsize=tick_fontsize,  # Font size
                color="black",  # Text color
                ha="right",  # Horizontal alignment
                va="center",  # Vertical alignment
            )
            if plot_title:
                title_text = f"\n\nComparison of landscape service suitability ratings for {energy} energy between the two study regions across landscape quality dimensions"
                # Add the suptitle to the top-right of the plot, outside the box
                plt.suptitle(
                    t=rf"$\mathbf{{Figure\ {fig_nr}}}${title_text}",  # The text for the suptitle
                    ha="left",  # Align the text to the left
                    va="center",  # Align the text vertically to the top
                    x=0.08,  # Adjust the horizontal position (closer to the right edge)
                    y=1.03,  # Adjust the vertical position (above the plot area)
                    fontsize=12,  # Font size
                    style="italic",
                )
            save_fn = self.main.paths.plot_boxplot_out(
                energy=energy,
                input_data=input_data,
                language=language,
            )

            if save:
                plt.savefig(save_fn, dpi=dpi, bbox_inches="tight")

            plt.show()

            # Turn off LaTeX rendering for the rest of the script
            rcParams["text.usetex"] = False  # Turn off LaTeX rendering
