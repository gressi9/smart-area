# modules/data.py

from typing import Any, Dict, List, TYPE_CHECKING, Optional, Tuple, Union

import numpy as np
import pandas as pd

if TYPE_CHECKING:
    from main import Main


# import custom utility functions
from core.utils import (
    validate_inputs,
)

# import custom data and variables
from core.survey import mappings


class Data:
    def __init__(self, main: "Main"):
        self.main = main
        self.df_survey = self._read_csv()
        self.valid_columns: List[str] = [
            k for k in mappings.Attributes.COLUMNS.values() if "ID" not in k
        ]

    # Initialize valid inputs for survey data
    @property
    def valid_categories(self):
        return self.df_survey["category"].unique().tolist()

    @property
    def valid_fields(self):
        return self.df_survey["field"].unique().tolist()

    @property
    def valid_ids(self):
        return self.df_survey.index.get_level_values(0).unique().tolist()

    @property
    def samplesize(self) -> int:
        """Returns the number of rows in the survey DataFrame."""
        return len(self.df_survey) if self.df_survey is not None else 0

    def _read_csv(self) -> pd.DataFrame:
        """Load and preprocess survey results from CSV file.

        Reads the survey results CSV from the configured path, renames columns to
        standardized names using the Attributes.COLUMNS mapping, and sets the first
        column as the index with name "ID". This method is called during Data class
        initialization to populate the df_survey attribute.

        Returns
        -------
        pd.DataFrame
            Processed survey DataFrame with standardized column names and ID index.
            The first column from the CSV becomes the index named "ID", and all other
            columns are renamed according to mappings.Attributes.COLUMNS.
        """
        df = pd.read_csv(
            filepath_or_buffer=self.main.paths._csv_survey_results,
            sep=",",
            header=0,
            index_col=0,
        )
        df.rename(columns=mappings.Attributes.COLUMNS, inplace=True)
        df.index.name = "ID"
        return df

    def get_count(
        self,
        column: str,
        index_column: Optional[str] = None,
        printer: bool = False,
        save: bool = False,
    ) -> pd.Series:
        """Compute value counts for a specified column in the survey DataFrame.

        Calculates the frequency distribution of unique values in the specified column.
        Can optionally group by another column before computing counts, enabling
        cross-tabulation analysis. Useful for analyzing categorical survey responses
        and demographic distributions.

        Parameters
        ----------
        column : str
            Name of the column for which to compute value counts. Must be a valid
            column name from valid_columns (excludes ID columns).
        index_column : Optional[str], optional
            If provided, group by this column before computing value counts for the
            specified column, creating a hierarchical Series. Must be a valid column
            name from valid_columns. By default None (no grouping).
        printer : bool, optional
            If True, prints the value counts to the console with region information.
            By default False.

        Returns
        -------
        Optional[pd.Series]
            Series containing value counts, either flat (if index_column is None) or
            hierarchically indexed by index_column and column values. Returns None if
            df_survey is not available.

        Raises
        ------
        ValueError
            If column or index_column are not valid column names.
        """
        validate_inputs(
            column,
            self.valid_columns,
            "column",
        )

        if index_column is not None:
            validate_inputs(
                index_column,
                self.valid_columns,
                "index_column",
            )

        if index_column:
            count = self.df_survey.groupby(index_column)[column].value_counts()
        else:
            count = self.df_survey[column].value_counts()
        if printer:
            print(
                f"Value count for column '{column}' in region {self.main.region}:\n{count}"
            )
        if save:
            count.to_excel(self.main.paths._count_table_out(column))
        return count

    def slice_data(
        self,
        slice_name: str,
        printer: bool = False,
    ) -> pd.Series:
        """Extract a subset of columns from the survey DataFrame based on a named slice.

        Retrieves a predefined set of columns from df_survey using column index ranges
        defined in mappings.SurveySlices.SLICES. Each slice represents a thematic group
        of survey questions (e.g., "landscapes", "expansion", "siting"). Returns a copy
        of the selected columns, preserving the original index.

        Parameters
        ----------
        slice_name : str
            Name of the predefined slice to extract. Must be a key in
            mappings.SurveySlices.SLICES (e.g., "landscapes", "energy_transition",
            "siting", "expansion", "law", "renewables").
        printer : bool, optional
            If True, prints the sliced DataFrame to the console with region information.
            By default False.

        Returns
        -------
        pd.DataFrame
            Copy of the survey DataFrame containing only the columns specified by the
            slice definition, with all rows and the original index preserved.

        Raises
        ------
        ValueError
            If slice_name is not a valid key in mappings.SurveySlices.SLICES.
        """
        validate_inputs(
            slice_name,
            list(mappings.SurveySlices.SLICES.keys()),
            "slice_name",
        )
        df_sliced = self.df_survey.iloc[
            :, mappings.SurveySlices.SLICES[slice_name].tolist()
        ].copy()
        if printer:
            print(
                f"Sliced dataframe for slice '{slice_name}' in region {self.main.region}:\n{df_sliced}\n"
            )
        return df_sliced

    def melt_data(
        self,
        slice_name: str,
        printer: bool = False,
        drop_na: bool = False,
    ) -> pd.DataFrame:
        """Transform sliced survey data from wide to long format with labeled questions.

        Converts wide-format survey data (where each question is a column) to long format
        (where questions become rows). Adds an "energy" column indicating whether questions
        relate to wind or PV (photovoltaic) energy based on question codes. Maps internal
        survey question codes to human-readable labels using slice-specific mappings.
        Useful for plotting, aggregation, and analysis requiring tidy data format.

        Parameters
        ----------
        slice_name : str
            Name of the predefined slice to melt. Must be a key in
            mappings.SurveySlices.SLICES. Determines which columns to melt and which
            label mapping to apply.
        printer : bool, optional
            If True, prints the melted DataFrame to the console with region information.
            By default False.
        drop_na : bool, optional
            If True, removes rows where the "values" column contains NaN (unanswered
            questions). By default False (retains all rows).

        Returns
        -------
        pd.DataFrame
            Long-format DataFrame with columns from mappings.Attributes.COLUMNS as
            id_vars, the slice_name as variable column (containing question labels),
            "values" column (containing responses), and "energy" column ("wind", "pv",
            or empty string). Question codes are mapped to readable labels when
            appropriate mappings exist.

        Raises
        ------
        ValueError
            If slice_name is not a valid key in mappings.SurveySlices.SLICES.
        """
        validate_inputs(
            slice_name,
            list(mappings.SurveySlices.SLICES.keys()),
            "slice_name",
        )

        df_survey_sliced = self.slice_data(slice_name)
        df_melted = pd.melt(
            df_survey_sliced.reset_index(),
            id_vars=[*mappings.Attributes.COLUMNS.values()],
            var_name=slice_name,
            value_name="values",
        )
        df_melted["energy"] = np.where(
            df_melted[slice_name].str.contains("W"),
            "wind",
            np.where(df_melted[slice_name].str.contains("PV"), "pv", ""),
        )

        # Map survey codes to readable labels based on slice type
        slice_mapping = {
            "energy_transition": mappings.SurveyQuestions.GENERAL,
            "energy_sources": mappings.SurveyQuestions.SOURCES,
            "energy_transition_statements": mappings.SurveyQuestions.STATEMENTS,
            "expansion": mappings.SurveyQuestions.EXPANSION,
            "law": mappings.SurveyQuestions.LAW,
            "siting": mappings.SurveyQuestions.SITING,
            "siting_statements": mappings.SurveyQuestions.SITING_STATEMENTS,
            "landscapes": mappings.Landscapes.LABELS_FULL,
            "renewables": mappings.SurveyQuestions.RE_GENERAL,
            "renewables_expansion": mappings.SurveyQuestions.RE_EXPANSION,
        }

        if slice_name in slice_mapping:
            df_melted[slice_name] = df_melted[slice_name].map(slice_mapping[slice_name])
        if printer:
            print(
                f"Melted dataframe for slice '{slice_name}' in region {self.main.region}:\n{df_melted}\n"
            )
        if drop_na:
            return df_melted.dropna(subset=["values"])
        else:
            return df_melted

    def get_clean_data_landscapes(
        self,
        type: str,
    ) -> Union[pd.DataFrame, pd.Series]:
        """Returns cleaned data for landscapes in either wide or long format."""
        validate_inputs(
            type,
            ["wide", "long"],
            "type",
        )
        if type == "wide":
            return self.slice_data("landscapes").drop(
                columns=[
                    k
                    for k in list(mappings.Attributes.COLUMNS.values())
                    if "ID" not in k
                ]
            )
        elif type == "long":
            df = self.melt_data("landscapes").drop(
                columns=[
                    k
                    for k in list(mappings.Attributes.COLUMNS.values())
                    if "ID" not in k
                ]
            )
            df["landscapes"] = df["landscapes"].replace(mappings.Landscapes.GIS)
            df["region"] = self.main.region
            return df
        else:
            # Return an empty DataFrame if type is not recognized
            return pd.DataFrame()

    def subset_id(
        self,
        column: str,
        printer: bool = False,
    ) -> Dict[Any, List[Any]]:
        """Create a dictionary mapping column values to lists of respondent IDs.

        Groups the survey DataFrame by unique values in the specified column and returns
        a dictionary where each key is a unique column value and each value is the list
        of survey respondent IDs (as strings) that have that column value. Useful for
        identifying cohorts of respondents belonging to specific categories (e.g., by
        field of study, demographic category, or response patterns).

        Parameters
        ----------
        column : str
            Name of the column to group by. Must be a valid column name from
            valid_columns (excludes ID columns). Typically a categorical variable
            like "field", "category", or demographic attributes.
        printer : bool, optional
            If True, prints the ID dictionary to the console with region information.
            By default False.

        Returns
        -------
        Dict[Any, List[Any]]
            Dictionary mapping each unique value in the specified column to a list of
            respondent IDs (as strings) who have that value. Keys are the unique column
            values, values are lists of ID strings.

        Raises
        ------
        ValueError
            If column is not a valid column name in valid_columns.
        """
        validate_inputs(
            column,
            self.valid_columns,
            "column",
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
                f"ID dictionary for column '{column}' in region {self.main.region}:\n{subset_id_dict}\n"
            )
        return subset_id_dict

    def subset_data_by_value(
        self,
        column: str,
        subset_value: str,
        slice_name: str,
        printer: bool = False,
    ) -> Tuple[pd.DataFrame, List[str]]:
        """Filter melted survey data by a specific column value and return matching rows and IDs.

        Melts the specified slice of survey data into long format, then filters to retain
        only rows where the specified column equals the given value. Returns both the
        filtered DataFrame (in long format with question labels) and a list of unique
        respondent IDs matching the filter criteria. Useful for cohort analysis and
        extracting responses from specific demographic groups or categories.

        Parameters
        ----------
        column : str
            Name of the column to filter by. Must be a valid column name from
            valid_columns (excludes ID columns). Typically a demographic or categorical
            variable like "field", "category", or other grouping attributes.
        subset_value : str
            Specific value within the column to filter for. Must be a valid unique value
            present in the specified column of the survey DataFrame.
        slice_name : str
            Name of the predefined slice to melt before filtering. Must be a key in
            mappings.SurveySlices.SLICES (e.g., "landscapes", "expansion", "siting").
        printer : bool, optional
            If True, prints the filtered DataFrame and ID list to the console with
            region information. By default False.

        Returns
        -------
        Tuple[pd.DataFrame, List[str]]
            Two-element tuple containing:
            - Filtered DataFrame in long format with only rows matching the subset_value
            - List of unique respondent IDs (as strings) in the filtered data

        Raises
        ------
        ValueError
            If column, subset_value, or slice_name are not valid values.
        """
        validate_inputs(
            column,
            self.valid_columns,
            "column",
        )
        valid_subset_values = self.df_survey[column].unique().tolist()
        validate_inputs(
            subset_value,
            valid_subset_values,
            "subset_value",
        )
        validate_inputs(
            slice_name,
            list(mappings.SurveySlices.SLICES.keys()),
            "slice_name",
        )

        df_melted = self.melt_data(slice_name)
        df_subset = df_melted[df_melted[column] == subset_value]
        subset_id_list = df_subset["ID"].astype(str).unique().tolist()

        if printer:
            print(
                f"Dataframe for {subset_value} in column '{column}' for region {self.main.region}:\n{df_subset}\n"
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
        """Calculate mean landscape preference values grouped by category/field and energy type.

        Melts the "landscapes" slice of survey data and computes the mean response values
        for each combination of the grouping variable (field or category), landscape type,
        and energy type (wind or PV). Useful for comparing average preferences across
        different demographic groups, landscapes, and renewable energy technologies.
        Optionally exports results to Excel for reporting.

        Parameters
        ----------
        group_by : str
            Column name to group by before calculating means. Must be either "field"
            (field of study) or "category" (demographic category). This becomes the
            first level of grouping alongside landscapes and energy types.
        printer : bool, optional
            If True, prints the mean values DataFrame to the console with region
            information. By default False.
        save : bool, optional
            If True, saves the mean values DataFrame to an Excel file at the path
            specified by self.main.paths.mean_per_landscape_excel_out(). By default False.

        Returns
        -------
        Optional[pd.DataFrame]
            DataFrame with columns [group_by, "landscapes", "energy", "values"] where
            "values" contains the mean preference score for each combination. Index
            is reset (RangeIndex). Returns None if calculation fails.

        Raises
        ------
        ValueError
            If group_by is not "field" or "category".
        """
        validate_inputs(
            group_by,
            ["field", "category"],
            "group_by",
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
                f"Mean values per landscape and energy grouped by '{group_by}' in region {self.main.region}:\n{mean_values}"
            )
        if save:
            mean_values.to_excel(self.main.paths.mean_per_landscape_excel_out())

        return mean_values
