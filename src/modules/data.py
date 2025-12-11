# modules/data.py

from typing import Any, Dict, List, TYPE_CHECKING, Optional, Tuple, Union

import numpy as np
import pandas as pd


if TYPE_CHECKING:
    from src.main import Main


# import custom utility functions
from core.utils import (
    validate_inputs,
)

# import custom data and variables
from core.survey import mappings


class Data:
    def __init__(self, main: "Main"):
        self.main = main
        self.df_survey = self.read_csv()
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

    def read_csv(self) -> pd.DataFrame:
        """Reads the CSV file and processes it into a DataFrame."""
        df = pd.read_csv(
            filepath_or_buffer=self.main.filepaths["csv"],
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
    ) -> Optional[pd.Series]:
        """
        Returns the value counts for a specified column in the survey DataFrame.
        Parameters:
            column (str): The name of the column for which to compute value counts.
            index_column (Optional[str], optional): If provided, group by this column before computing value counts.
            printer (bool, optional): If True, prints the value counts to the console.
        Returns:
            Optional[pd.Series]: A pandas Series containing the value counts, optionally grouped by `index_column`.
                                 Returns None if the survey DataFrame is not available.
        Raises:
            ValueError: If `column` or `index_column` (if provided) are not valid columns.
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
        if self.df_survey is not None:
            if index_column:
                count = self.df_survey.groupby(index_column)[column].value_counts()
            else:
                count = self.df_survey[column].value_counts()
            if printer:
                print(
                    f"Value count for column '{column}' in region {self.main.region}:\n{count}"
                )
            return count
        return None

    def slice_data(
        self,
        slice_name: str,
        printer: bool = False,
    ) -> pd.Series:
        """Returns a sliced DataFrame based on the provided slice name."""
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
        """Melts the data for the specified slice name."""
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
        """Returns a dictionary of IDs for each value in a specified column."""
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
        """Returns a subset of data for a specific column and value, and a list of IDs."""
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
        """Returns the mean value per landscape and energy grouped by the specified column."""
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
            mean_values.to_excel(
                f"{self.main.outpaths['excel']}{self.main.short}_mean_values_landscape_energy.xlsx"
            )

        return mean_values
