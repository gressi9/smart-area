# -*- coding: utf-8 -*-
"""
Created on Tue Apr  2 11:18:40 2024

@author: gresshlu
"""

from matplotlib import pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
from scipy.stats import mannwhitneyu, wilcoxon, friedmanchisquare
from typing import Dict, Optional, List, Union

from class_lq import LQ

class Data(LQ):
    """Class for handling survey data related to renewable energy and energy transition."""
      
    attributes_dict: Dict[str, str] = {
        'ID': 'ID',
        'attribute_1': 'stakeholder',
        'attribute_2': 'category',
        'attribute_3': 'field',
        'attribute_4': 'region',
        'attribute_12': 'place'
    }
    
    valid_columns: List[str] = [k for k in attributes_dict.values() if 'ID' not in k]
    
    energy_transition_dict: Dict[str, str] = {
        'EE1_SQ001': 'What is your personal attitude towards the energy transition in Germany?',
        'EE1_SQ002': 'What is your personal attitude towards the energy transition in the region?',
        'EE1_SQ003': 'To what extent have you been involved with the energy transition in the region?',
        'EE1_SQ004': 'How do you think the energy transition will affect the landscape in your immediate neighbourhood?',
        'EE1_SQ005': 'How would you assess a change in the landscape in your immediate neighbourhood as a result of the energy transition?'
    }
    
    energy_sources_dict: Dict[str, str] = {
        'EE2_SQ001': 'gas',
        'EE2_SQ002': 'coal',
        'EE2_SQ003': 'oil',
        'EE2_SQ004': 'nuclear power',
        'EE2_SQ005': 'wind energy',
        'EE2_SQ006': 'solar energy',
        'EE2_SQ007': 'biomass',
        'EE2_SQ008': 'hydropower',
        'EE2_SQ009': 'geothermal energy',
        'EE2_SQ010': 'no answer'
    }
    
    energy_transition_statements_dict: Dict[str, str] = {
        'EE3_SQ001': 'Implementing the energy transition in Germany is a necessity.',
        'EE3_SQ002': 'Implementing the energy transition in the region is a necessity.',
        'EE3_SQ003': "I think that the energy transition can be implemented in Germany in line with the government's targets.",
        'EE3_SQ004': "I think that the energy transition can be implemented in the region in line with the government's targets.",
        'EE3_SQ005': 'I am willing to accept changes to the landscape in my immediate neighbourhood so that the energy transition can be achieved.'
    }
    
    expansion_dict: Dict[str, str] = {
        'EE4_SQ001': 'pace of expansion of renewable energies in the region',
        'EE4_SQ002': 'public participation opportunities in the planning of renewable energies in the region',
        'EE4_SQ003': 'current allocation and use of space for renewable energies in the region'
    }
    
    law_dict: Dict[str, str] = {
        'EE6_SQ001': 'How should the legal framework for the planning of renewable energies be organised?'
    }
    
    siting_dict: Dict[str, str] = {
        'EE7_SQ001': 'At what level should the siting of renewable energies be decided?',
        'EE7_SQ002': 'Who should be the executing agencies for renewable energy projects?'
    }
    
    siting_statements_dict: Dict[str, str] = {
        'EE8_SQ001': 'I think it is right how the siting of renewable energies is currently being organised.',
        'EE8_SQ002': 'I have sufficient access to information on the siting process of renewable energies.',
        'EE8_SQ003': 'The process of choosing a site for renewable energies is transparent and comprehensible for me.'
    }
    
    landscapes_dict: Dict[str, str] = {
        'W3_SQ001': 'provision of space for recreation,\ntourism, and leisure',
        'W3_SQ002': 'place of aesthetic\nlandscape perception',
        'W4_SQ001': 'agricultural land use',
        'W4_SQ002': 'forestal land use',
        'W4_SQ003': 'extraction of\n(mineral) raw materials',
        'W4_SQ004': 'provision of mobility\nand infrastructure',
        'W4_SQ005': 'archive of the cultural history\nand architectural heritage',
        'W5_SQ001': 'provision of\nsettlement areas',
        'W8_SQ001': 'ecological services',
        'W8_SQ002': 'provision of habitats\nfor animal and plant species',
        'W8_SQ003': 'regulation of\nthe water cycle',
        'PV3_SQ001': 'provision of space for recreation,\ntourism, and leisure',
        'PV3_SQ002': 'place of aesthetic\nlandscape perception',
        'PV4_SQ001': 'agricultural land use',
        'PV4_SQ002': 'forestal land use',
        'PV4_SQ003': 'extraction of\n(mineral) raw materials',
        'PV4_SQ004': 'provision of mobility\nand infrastructure',
        'PV4_SQ005': 'archive of the cultural history\nand architectural heritage',
        'PV5_SQ001': 'provision of\nsettlement areas',
        'PV8_SQ001': 'ecological services',
        'PV8_SQ002': 'provision of habitats\nfor animal and plant species',
        'PV8_SQ003': 'regulation of\nthe water cycle'
    }
    
    statistics_dict: Dict[str, str] = {
        'W3_SQ001': 'rtl_wind',
        'W3_SQ002': 'las_wind',
        'W4_SQ001': 'agr_wind',
        'W4_SQ002': 'wood_wind',
        'W4_SQ003': 'raw_wind',
        'W4_SQ004': 'tif_wind',
        'W4_SQ005': 'his_wind',
        'W5_SQ001': 'res_wind',
        'W8_SQ001': 'eco_wind',
        'W8_SQ002': 'pro_wind',
        'W8_SQ003': 'wat_wind',
        'PV3_SQ001': 'rtl_pv',
        'PV3_SQ002': 'las_pv',
        'PV4_SQ001': 'agr_pv',
        'PV4_SQ002': 'wood_pv',
        'PV4_SQ003': 'raw_pv',
        'PV4_SQ004': 'tif_pv',
        'PV4_SQ005': 'his_pv',
        'PV5_SQ001': 'res_pv',
        'PV8_SQ001': 'eco_pv',
        'PV8_SQ002': 'pro_pv',
        'PV8_SQ003': 'wat_pv'
    } 
    
    gis_dict: Dict[str, str] = {
        'provision of space for recreation,\ntourism, and leisure': 'RTL',
        'place of aesthetic\nlandscape perception': 'LAS',
        'agricultural land use': 'AGR',
        'forestal land use': 'WOOD',
        'extraction of\n(mineral) raw materials': 'RAW',
        'provision of mobility\nand infrastructure': 'TIF',
        'archive of the cultural history\nand architectural heritage': 'HIS',
        'provision of\nsettlement areas': 'RES',
        'ecological services': 'ECO',
        'provision of habitats\nfor animal and plant species': 'PRO',
        'regulation of\nthe water cycle': 'WAT'
    }
  
    renewables_dict: Dict[str, str] = {
        'W1_SQ001': 'How important is the increased expansion of renewable energy facilities in the region?',
        'W1_SQ002': 'To what extent have you been involved with the expansion of renewable energy facilities in the region?',
        'W1_SQ003': 'How do you rate the aesthetics of an renewable energy facility?',
        'W1_SQ004': 'How do you rate the aesthetics of landscapes in which renewable energy facilities are installed?',
        'PV1_SQ001': 'How important is the increased expansion of renewable energy facilities in the region?',
        'PV1_SQ002': 'To what extent have you been involved with the expansion of renewable energy facilities in the region?',
        'PV1_SQ003': 'How do you rate the aesthetics of an renewable energy facility?',
        'PV1_SQ004': 'How do you rate the aesthetics of landscapes in which renewable energy facilities are installed?'
    }
    
    renewables_expansion_dict: Dict[str, str] = {
        'W2_SQ001': 'pace of expansion of wind/solar in the region',
        'W2_SQ002': 'public participation opportunities in the planning of wind/solar in the region',
        'W2_SQ003': 'current allocation and use of space for wind/solar in the region',
        'PV2_SQ001': 'pace of expansion of wind/solar in the region',
        'PV2_SQ002': 'public participation opportunities in the planning of wind/solar in the region',
        'PV2_SQ003': 'current allocation and use of space for wind/solar in the region'
    }
        
    slices: Dict[str, np.ndarray] = {
        'energy_transition': np.r_[0:5, -5:0],
        'energy_sources': np.r_[5:14, -5:0],
        'energy_transition_statements': np.r_[15:20, -5:0],
        'expansion': np.r_[20:23, -5:0],
        'law': np.r_[24:25, -5:0],
        'siting': np.r_[25:27, -5:0],
        'siting_statements': np.r_[27:30, -5:0],
        'landscapes': np.r_[37:45, 47:50, 57:65, 67:70, -5:0],
        'renewables': np.r_[30:34, 50:54, -5:0],
        'renewables_expansion': np.r_[34:37, 54:57, -5:0],
        'complete': np.r_[0:79]
    }
    
    dpi: int = 1200
            
    def __init__(self, filepaths: Dict[str, str], region: str, short: str, crs: str, outpaths: Dict[str, str], slices: Optional[Dict[str, np.ndarray]] = None):
        super().__init__(filepaths, region, short, crs, outpaths)

        self.slices = slices or self.slices
        
        # Load the CSV data from the survey once in the constructor
        self.df_survey = self.read_csv()
        
    @property
    def samplesize(self) -> int:
        """Returns the number of rows in the survey DataFrame."""
        return len(self.df_survey) if self.df_survey is not None else 0    
            
    def read_csv(self) -> Optional[pd.DataFrame]:
        """Reads the CSV file and processes it into a DataFrame."""
        try:
            df = pd.read_csv(filepath_or_buffer=self.filepaths['csv'], sep=',', header=0, index_col=0)
            df.rename(columns=self.attributes_dict, inplace=True)
            df.index.name = 'ID'
            return df
        except Exception as e:
            print(f"Error loading data: {e}")
            return None
        
    def get_count(self, column: str, printer: bool = False) -> Optional[pd.Series]:
        """Returns the value counts for a specified column."""
        if column not in self.valid_columns:
            raise ValueError(f"Invalid value for column: {column}.\n\nExpected one of {self.valid_columns}")
        if self.df_survey is not None:
            count = self.df_survey[column].value_counts()
            if printer:
                print(f"Value count for column '{column}' in region {self.region}:\n{self.count}\n")
            return count
        return None
        
    def slice_data(self, slice_name: str, printer: bool = False) -> pd.DataFrame:
        """Returns a sliced DataFrame based on the provided slice name."""
        if slice_name not in self.slices:
            raise ValueError(f"Invalid value for slice_name: {slice_name}.\n\nExpected one of {list(self.slices.keys())}")
        df_sliced = self.df_survey.iloc[:, self.slices[slice_name].tolist()].copy()
        if printer:
            print(f"Sliced dataframe for slice '{slice_name}' in region {self.region}:\n{df_sliced}\n")
        return df_sliced
    
    def get_respondent_level_data_landscapes(self):
        return self.slice_data("landscapes").drop(columns=[k for k in list(self.attributes_dict.values()) if 'ID' not in k])
    
    def melt_data(self, slice_name: str, printer: bool = False) -> pd.DataFrame:
        """Melts the data for the specified slice name."""
        df_survey_sliced = self.slice_data(slice_name)
        df_melted = pd.melt(df_survey_sliced.reset_index(), id_vars=[*self.attributes_dict.values()],
                            var_name=slice_name, value_name='values')
        df_melted['energy'] = np.where(df_melted[slice_name].str.contains('W'), 'wind', 
                                       np.where(df_melted[slice_name].str.contains('PV'), 'pv', ''))
        df_melted[slice_name] = df_melted[slice_name].map(getattr(self, slice_name + '_dict'))
        if printer:
            print(f"Melted dataframe for slice '{slice_name}' in region {self.region}:\n{df_melted}\n")
        return df_melted
    
    def melt_drop_na(self, slice_name: str) -> pd.DataFrame:
        """Melts the data and drops rows with NA values."""
        df_melted = self.melt_data(slice_name)
        return df_melted.dropna(subset=['values'])
        
    def subset_id(self, column: str, printer: bool = False) -> Dict[str, List[str]]:
        """Returns a dictionary of IDs for each value in a specified column."""
        if column not in self.valid_columns:
            raise ValueError(f"Invalid value for column: {column}.\n\nExpected one of {self.valid_columns}")
            
        # Group by the specified column
        grouped = self.df_survey.groupby(column)
        
        # Create the subset_id_dict by using a dictionary comprehension
        subset_id_dict = {
            group_name: df.index.get_level_values('ID').unique().astype(str).tolist()
            for group_name, df in grouped
        }
        if printer:
            print(f"ID dictionary for column '{column}' in region {self.region}:\n{subset_id_dict}\n")
        return subset_id_dict
        
    def subset_data_by_value(self, column: str, subset_value: str, slice_name: str, printer: bool = False) -> Union[pd.DataFrame, List[str]]:
        """Returns a subset of data for a specific column and value, and a list of IDs."""
        if column not in self.valid_columns:
            raise ValueError(f"Invalid value for column: {column}.\n\nExpected one of {self.valid_columns}")
        valid_subsets = self.df_survey[column].unique()
        if subset_value not in valid_subsets:
            raise ValueError(f"Invalid value for subset_value: {subset_value}.\n\nExpected one of {valid_subsets}")
            
        df_melted = self.melt_data(slice_name)
        df_subset = df_melted[df_melted[column] == subset_value]
        subset_id_list = df_subset['ID'].astype(str).unique().tolist()
        
        if printer:
            print(f"Dataframe for {subset_value} in column '{column}' for region {self.region}:\n{df_subset}\n")
            print(f"ID list for {subset_value} in column '{column}': {subset_id_list}\n")
        return df_subset, subset_id_list
    
    def run_mann_whitney_u(self, series1: pd.Series, series2: pd.Series) -> Dict[str, float]:
        stat, p_value = mannwhitneyu(series1, series2, alternative="two-sided")
        return {"U-statistic": stat, "p_value": p_value}
    
    def mann_whitney_u_test(self, other_region, landscapes: List[str] = None, compare_means: bool = True) -> pd.DataFrame:      
        # Slice and validate data
        self_df = self.get_respondent_level_data_landscapes()
        other_df = other_region.get_respondent_level_data_landscapes()
        self_df.rename(columns=self.statistics_dict, inplace=True)
        other_df.rename(columns=self.statistics_dict, inplace=True)
        valid_columns = self_df.columns.tolist()
        
        # Handle column validation
        if landscapes is None:
            landscapes = valid_columns
        else:
            invalid_columns = [col for col in landscapes if col not in valid_columns]
            if invalid_columns:
                raise ValueError(f"Invalid landscape(s): {', '.join(invalid_columns)}. Expected columns: {valid_columns}")
        
        results = []

        # Compare means if required
        if compare_means:
            for label, col_slice in {
                "Overall suitability": slice(None),
                "Wind suitability": slice(0, 11),
                "PV suitability": slice(11, None),
            }.items():
                self_means = self_df.iloc[:, col_slice].mean(axis=1, skipna=True)
                other_means = other_df.iloc[:, col_slice].mean(axis=1, skipna=True)
                result = self.run_mann_whitney_u(self_means, other_means)
                results.append({
                    "comparison": label,
                    "region_1": self.short,
                    "region_2": other_region.short,
                    **result
                })
        
        # Compare specific landscapes
        for landscape in landscapes:
            self_values = self_df[landscape].dropna()
            other_values = other_df[landscape].dropna()
            result = self.run_mann_whitney_u(self_values, other_values)
            results.append({
                "comparison": f"Landscape: {landscape}",
                "region_1": self.region,
                "region_2": other_region.region,
                **result
            })

        return pd.DataFrame(results)
    
    def pairwise_comparison(self, energy: str = None, landscapes: List[str] = None) -> pd.DataFrame:
        # Validate landscape columns
        self_df = self.get_respondent_level_data_landscapes()
        self_df.rename(columns=self.statistics_dict, inplace=True)
        valid_columns = self_df.columns.tolist()
        
        # Handle column validation
        if landscapes is None:
            landscapes = valid_columns
        else:
            invalid_columns = [col for col in landscapes if col not in valid_columns]
            if invalid_columns:
                raise ValueError(f"Invalid landscape(s): {', '.join(invalid_columns)}. Expected columns: {valid_columns}")
        if energy:
            landscapes = [k for k in landscapes if energy in k]
        if len(landscapes) < 2:
            raise ValueError("At least two landscapes are required for comparison.")
        
        # Extract data for the selected landscapes
        data = self_df[landscapes].dropna()

        if len(landscapes) == 2:
            # Perform Wilcoxon signed-rank test
            stat, p_value = wilcoxon(data[landscapes[0]], data[landscapes[1]])
            results = {
                "Test": "Wilcoxon Signed-Rank",
                "Region": self.region,
                "Landscape 1": landscapes[0],
                "Landscape 2": landscapes[1],
                "Statistic": stat,
                "p_value": p_value
            }
            return pd.DataFrame([results])
        
        elif len(landscapes) > 2:
            # Perform Friedman test
            stat, p_value = friedmanchisquare(*[data[col] for col in landscapes])
            results = {
                "Test": "Friedman",
                "Region": self.region,
                "Landscapes": ", ".join(landscapes),
                "Statistic": stat,
                "p_value": p_value
            }
            return pd.DataFrame([results])
        
    def statistic_overview(self):
        df = self.get_respondent_level_data_landscapes()
        print(df.describe())
    def boxplot_landscapes(self):
        df = self.get_respondent_level_data_landscapes
        df.replace(0, np.nan, inplace=True)
        df_array = np.asarray(df)
        mask = ~np.isnan(df_array)
        filtered_data = [d[m] for d, m in zip(df_array.T, mask.T)]
        fig, ax = plt.subplots(figsize=(16,10))
        bp = ax.boxplot(filtered_data)
        plt.show()
        bp2 = sns.boxplot(filtered_data)
        plt.show()
        
    
filepaths_lauspree = {
    'lq_table': 'X:/SmartArea/Tabellen/LQ_lauspree.xlsx',
    'shapes': 'X:/SmartArea/Shapes/lauspree/*.shp',
    'csv': 'X:/SmartArea/Tabellen/lauspree_complete.csv'
    }
outpaths_lauspree = {
    'lq': 'X:/SmartArea/python/gis_export/lauspree/lq/shapes_lq/',
    'ls': 'X:/SmartArea/python/gis_export/lauspree/lq/shapes_ls/',
    'full': 'X:/SmartArea/python/gis_export/lauspree/lq/'
    }
lauspree = Data(
    filepaths = filepaths_lauspree,
    region = 'Lausitz-Spreewald',
    short = 'lauspree',
    crs = 'epsg:25833',
    outpaths = outpaths_lauspree
    )

filepaths_ingo = {
    'lq_table': 'X:/SmartArea/Tabellen/LQ_ingo.xlsx',
    'shapes': 'X:/SmartArea/Shapes/ingo/*.shp',
    'csv': 'X:/SmartArea/Tabellen/ingo_complete.csv'
    }
outpaths_ingo = {
    'lq': 'X:/SmartArea/python/gis_export/ingo/lq/shapes_lq/',
    'ls': 'X:/SmartArea/python/gis_export/ingo/lq/shapes_ls/',
    'full': 'X:/SmartArea/python/gis_export/ingo/lq/'
    }
ingo = Data(
    filepaths = filepaths_ingo,
    region = 'Ingolstadt',
    short = 'ingo',
    crs = 'epsg:25832',
    outpaths = outpaths_ingo
    )


results = ingo.mann_whitney_u_test(other_region=lauspree)
print(results)
print(ingo.pairwise_comparison(landscapes=['rtl_wind', "rtl_pv"]))
print(lauspree.pairwise_comparison(landscapes=['rtl_wind', "rtl_pv", "agr_wind"]))
# ingo.statistic_overview()