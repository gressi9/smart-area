# -*- coding: utf-8 -*-
"""
Created on Tue Apr  2 11:18:40 2024

@author: gresshlu
"""

import string
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from plottable import Table, ColDef
import seaborn as sns
import pandas as pd
import numpy as np
from scipy.stats import mannwhitneyu, wilcoxon, friedmanchisquare, shapiro
from typing import Dict, Optional, List, Union

plt.rcdefaults()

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
    
    pairwise_dict: Dict[str, str] = {
        'W3_SQ001': 'rtl_wind',
        'W3_SQ002': 'las_wind',
        'W4_SQ001': 'agr_wind',
        'W4_SQ002': 'FOR_wind',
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
        'PV4_SQ002': 'FOR_pv',
        'PV4_SQ003': 'raw_pv',
        'PV4_SQ004': 'tif_pv',
        'PV4_SQ005': 'his_pv',
        'PV5_SQ001': 'res_pv',
        'PV8_SQ001': 'eco_pv',
        'PV8_SQ002': 'pro_pv',
        'PV8_SQ003': 'wat_pv'
    }
    
    codes_dict: Dict[str, str] = {
        'W3_SQ001': 'RTL',
        'W3_SQ002': 'LAS',
        'W4_SQ001': 'AGR',
        'W4_SQ002': 'FOR',
        'W4_SQ003': 'RAW',
        'W4_SQ004': 'TIF',
        'W4_SQ005': 'HIS',
        'W5_SQ001': 'RES',
        'W8_SQ001': 'ECO',
        'W8_SQ002': 'PRO',
        'W8_SQ003': 'WAT',
        'PV3_SQ001': 'RTL',
        'PV3_SQ002': 'LAS',
        'PV4_SQ001': 'AGR',
        'PV4_SQ002': 'FOR',
        'PV4_SQ003': 'RAW',
        'PV4_SQ004': 'TIF',
        'PV4_SQ005': 'HIS',
        'PV5_SQ001': 'RES',
        'PV8_SQ001': 'ECO',
        'PV8_SQ002': 'PRO',
        'PV8_SQ003': 'WAT'
    } 
    
    gis_dict: Dict[str, str] = {
        'provision of space for recreation,\ntourism, and leisure': 'RTL',
        'place of aesthetic\nlandscape perception': 'LAS',
        'agricultural land use': 'AGR',
        'forestal land use': 'FOR',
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
    
    wind_order_questions_ls = [
    'W3_SQ001', 'W3_SQ002', 'W4_SQ001', 'W4_SQ002', 'W4_SQ003', 'W5_SQ001', 'W4_SQ004', 'W4_SQ005',  'W8_SQ001', 'W8_SQ002', 'W8_SQ003'
    ]
    pv_order_questions_ls = [
        'PV3_SQ001', 'PV3_SQ002', 'PV4_SQ001', 'PV4_SQ002', 'PV4_SQ003', 'PV5_SQ001',  'PV4_SQ004', 'PV4_SQ005', 'PV8_SQ001', 'PV8_SQ002', 'PV8_SQ003'
    ]
    
    order_questions_ls = [
        'W3_SQ001', 'W3_SQ002', 'W4_SQ001', 'W4_SQ002', 'W4_SQ003', 'W5_SQ001', 'W4_SQ004', 'W4_SQ005',  'W8_SQ001', 'W8_SQ002', 'W8_SQ003',
        'PV3_SQ001', 'PV3_SQ002', 'PV4_SQ001', 'PV4_SQ002', 'PV4_SQ003', 'PV5_SQ001',  'PV4_SQ004', 'PV4_SQ005', 'PV8_SQ001', 'PV8_SQ002', 'PV8_SQ003'
    ]
    
    dpi: int = 1200
            
    def __init__(self, filepaths: Dict[str, str], region: str, short: str, crs: str, outpaths: Dict[str, str], slices: Optional[Dict[str, np.ndarray]] = None):
        super().__init__(filepaths, region, short, crs, outpaths)

        self.slices = slices or self.slices
        
        # Load the CSV data from the survey once in the constructor
        self.df_survey = self.read_csv()
        
        self.valid_ls_survey = [x for x in self.valid_ls if x not in ['MIL', 'TEX']]
        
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
                print(f"Value count for column '{column}' in region {self.region}:\n{count}")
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
    
    def get_clean_data_landscapes(self, type: str):
        if type == "wide":
            return self.slice_data("landscapes").drop(columns=[k for k in list(self.attributes_dict.values()) if 'ID' not in k])
        if type == "long":
            df = self.melt_data("landscapes").drop(columns=list(self.attributes_dict.values()))
            df['landscapes'] = df['landscapes'].replace(self.gis_dict)
            return df
        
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
        # Format the p-value
        if p_value < 0.0001:
            p_value_formatted = "<0.0001"
        else:
            p_value_formatted = f"{p_value:.4f}"  # Round to four digits after the decimal
        return {"U-statistic": stat, "P value": p_value_formatted}
    
    def mann_whitney_u_test(self, other_region = None, landscapes: List[str] = None, compare_means: bool = False) -> pd.DataFrame:
        other_region = lauspree if self.short == "ingo" else ingo
        # Slice and validate data
        self_df = self.get_clean_data_landscapes(type="wide")
        other_df = other_region.get_clean_data_landscapes(type="wide")
        self_df.rename(columns=self.pairwise_dict, inplace=True)
        other_df.rename(columns=self.pairwise_dict, inplace=True)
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
                    "region_1": self.region,
                    "region_2": other_region.region,
                    **result
                })
        
        # Compare specific landscapes
        for landscape in landscapes:
            self_values = self_df[landscape].dropna()
            other_values = other_df[landscape].dropna()
            result = self.run_mann_whitney_u(self_values, other_values)
            results.append({
                "landscapes": f"{landscape.split("_")[0].upper()}",
                "energy": f"{landscape.split("_")[1]}",
                "region_1": self.region,
                "region_2": other_region.region,
                **result
            })

        return pd.DataFrame(results)
    
    def pairwise_comparison(self, energy: str = None, landscapes: List[str] = None) -> pd.DataFrame:
        # Validate landscape columns
        self_df = self.get_clean_data_landscapes(type="wide")
        self_df.rename(columns=self.pairwise_dict, inplace=True)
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
        
    def shapiro_test(self):
        results = []
        df =  self.get_clean_data_landscapes("wide")
        print(df.columns)
        for col in df.columns:
            data = df[col]
            w, p_value = shapiro(data, nan_policy="omit")
            results.append(
                {"landscape": col,
                 "region": self.short,
                 "w-statistic": w,
                 "p-value": p_value.round(4)}
            )
        
        return pd.DataFrame(results)
                
    def boxplot_landscapes(self, save: bool = False):
        # Determine the other region based on self.short
        other_region = lauspree if self.short == "ingo" else ingo
        
        # Fetch data for both regions
        data = {
            self.region: self.get_clean_data_landscapes(type="wide"),
            other_region.region: other_region.get_clean_data_landscapes(type="wide")
        }

        # Initialize plot
        fig, axes = plt.subplots(2, 2, figsize=(10, 6), sharex=False, sharey=True)
        
        # Adjust spacing between rows
        plt.subplots_adjust(hspace=5)
        
        # Letter enumeration for titles
        titles = iter(string.ascii_uppercase)
        title_pad = 5
        fontsize = 10
        tick_fontsize = 9

        # Boxplot customization options
        boxprops = dict(color="black", linewidth=1)
        whiskerprops = dict(color="grey", linestyle="--", linewidth=.75)
        capprops = dict(color="black", linewidth=1)
        medianprops = dict(color="red", linewidth=1)
        flierprops = dict(marker="o", color="black", markersize=3, alpha=.8)
        meanprops = dict(color="blue", linestyle="--", linewidth=1)
        patch_artist = False
                
        # Iterate over the data and plot
        for i, (region_name, df) in enumerate(data.items()):
            # Separate into wind and PV data
            landscapes_order = self.valid_ls_survey
            df_wind = df.loc[:, df.columns.str.startswith('W')]
            df_pv = df.loc[:, df.columns.str.startswith('PV')]
            
            df_wind = df_wind.loc[:, self.wind_order_questions_ls]
            df_pv = df_pv.loc[:, self.pv_order_questions_ls]
            
            # Plot wind data
            axes[i, 0].boxplot(
                df_wind.dropna().values,
                tick_labels=self.valid_ls_survey,
                patch_artist=patch_artist,
                boxprops=boxprops,
                whiskerprops=whiskerprops,
                capprops=capprops,
                medianprops=medianprops,
                flierprops=flierprops,
                showmeans=True,
                meanline=True,
                meanprops=meanprops
            )
            # Ensure spines are visible
            for spine in axes[i, 0].spines.values():
                spine.set_visible(True)
                
            axes[i, 0].set_title(rf"$\mathbf{{{next(titles)}\ }}$" + f"{region_name} - Wind", pad=title_pad, fontsize=fontsize, loc="left")
            axes[i, 0].tick_params(axis="x", labelsize=tick_fontsize, direction="in")
            axes[i, 0].tick_params(axis="y", labelsize=tick_fontsize, direction="in")
            axes[i, 0].set_ylabel("suitability of landscape")

            # Plot PV data
            axes[i, 1].boxplot(
                df_pv.dropna().values,
                tick_labels=self.valid_ls_survey,
                patch_artist=patch_artist,
                boxprops=boxprops,
                whiskerprops=whiskerprops,
                capprops=capprops,
                medianprops=medianprops,
                flierprops=flierprops,
                showmeans=True,
                meanline=True,
                meanprops=meanprops
            )
            # Ensure spines are visible
            for spine in axes[i, 1].spines.values():
                spine.set_visible(True)
                
            axes[i, 1].set_title(rf"$\mathbf{{{next(titles)}\ }}$" + f"{region_name} - PV", pad=title_pad, fontsize=fontsize, loc="left")
            axes[i, 1].tick_params(axis="x", labelsize=tick_fontsize, direction="in")
            axes[i, 1].tick_params(axis="y", labelsize=tick_fontsize, direction="in")
            
            axes[i, 0].tick_params(axis="x", length=0)  # Remove x-tick marks from the first subplot
            axes[i, 1].tick_params(axis="x", length=0)  # Remove x-tick marks from the second subplot
            
            # Ensure the x-tick labels are not bold
            for ax in axes.flat:
                for label in ax.get_xticklabels():
                    label.set_fontweight('normal')
            
            blue_line_obj = Line2D([], [], color='blue', linestyle='--', lw=1, label="Mean")
            red_line_obj = Line2D([], [], color='red', linestyle='-', lw=1, label="Median")
            handles = [blue_line_obj, red_line_obj]
            labels = ["Mean", "Median"]
            fig.legend(handles=handles, labels=labels, loc="lower left", bbox_to_anchor=(0.415, -0.05), ncols=len(handles), fontsize=9, frameon=False)

        fig.suptitle("Figure 2", x=0.00, y=.98, ha="left", fontsize=11, weight="bold")
        # Adjust layout
        plt.tight_layout()
        
        save_fn = f"X:/SmartArea/python/plots/charts/boxplot/boxplot_landscapes.png"
        self.check_existing_directory(save_fn)
        if save:
            plt.savefig(save_fn, dpi=self.dpi, bbox_inches="tight")
        plt.show()
        
    def create_statistics_table(self, save: bool = False):
        other_region = lauspree if self.short == "ingo" else ingo
        # Fetch data for both regions
        data = {
            self.region: self.get_clean_data_landscapes('long'),
            other_region.region: other_region.get_clean_data_landscapes('long')
        }
        
        stats_tables = []
        agg_list = ["count", "mean", "median", "std"]
        region_names = list(data.keys())
        
        for region_name, df in data.items():
            df_grouped = df.groupby(['landscapes', 'energy'])
            stats = df_grouped["values"].agg(agg_list).reset_index().round(2)
            # # Set custom order for the 'energy' column
            # energy_order = ["wind", "pv"]
            # stats["energy"] = pd.Categorical(stats["energy"], categories=energy_order, ordered=True)
            # landscapes_order = self.valid_ls_survey
            # stats["landscapes"] = pd.Categorical(stats["landscapes"], categories=landscapes_order, ordered=True)
            # stats = stats.sort_values(by=["energy", "landscapes"]) # sort by energy first and then by landscapes, keeping the energy order intact
            stats_tables.append(stats)

        combined_table = pd.concat(stats_tables, axis=1, keys=[self.region, other_region.region])
        # Drop columns with duplicate data
        combined_table = combined_table.loc[:, ~combined_table.T.duplicated()]
        # rename stats columns with region name
        combined_table.columns = [f"{key}_{col}" if col in agg_list else col for key, col in combined_table.columns]
        # merge the results of mann-whitney-u test to table
        combined_table_plus_whitney = pd.merge(combined_table, self.mann_whitney_u_test(), on=["landscapes", "energy"])
        combined_table_plus_whitney = combined_table_plus_whitney.drop(columns=[col for col in combined_table_plus_whitney.columns if "region" in col])
        
        # Define the custom formatter for P values
        def p_value_formatter(value):
            try:
                # Check if the value can be converted to a float
                p_value = float(value)
                if p_value < 0.05:
                    # Return bold for significant values
                    return f"*{p_value:.4f}"
                return f"{p_value:.4f}"  # Round numeric P values to 4 decimals
            except ValueError:
                # Return string values as-is (e.g., "<0.001")
                return value
        
        column_definitions = [ColDef(name=col, title=stat.capitalize(), group=f"{group} (n={size})", width=.33)
                              for col in combined_table_plus_whitney.columns
                              for group, size in zip(region_names, [self.samplesize, other_region.samplesize])
                              for stat in agg_list
                              if any(stat in col for stat in agg_list) and group in col and stat in col]
        landscape_def = ColDef(name="landscapes", title="Landscapes", width=.44, border="right", textprops={"ha": "left", "weight": "bold"})
        whitney_def = [ColDef(name="U-statistic", group="Mann-Whitney-U Test", width=.3), ColDef(name="P value", title=r"$\it{p}$ value", group="Mann-Whitney-U Test", width=.3, formatter=p_value_formatter)]
        count_def = [ColDef(name="Ingolstadt_count", title=r"$\it{n}$", group="Ingolstadt (n=80)", width=.2), ColDef(name="Lausitz-Spreewald_count", title=r"$\it{n}$", group="Lausitz-Spreewald (n=66)", width=.2)]
        column_definitions = [*column_definitions, landscape_def, *whitney_def, *count_def]
        
        wind_df_regions = combined_table_plus_whitney[combined_table["energy"] == 'wind']
        wind_df_regions = wind_df_regions.drop(columns="energy")
        pv_df_regions = combined_table_plus_whitney[combined_table["energy"] == 'pv']
        pv_df_regions = pv_df_regions.drop(columns="energy")
        regional_dfs = {"wind": wind_df_regions,
                        "pv": pv_df_regions}
        
        
        for i, (energy, data) in enumerate(regional_dfs.items()):
            landscapes_order = self.valid_ls_survey
            data["landscapes"] = pd.Categorical(data["landscapes"], categories=landscapes_order, ordered=True)
            data = data.sort_values(by="landscapes")
            data.to_excel(f"C:/Users/gresshlu/Documents/{energy}_table.xlsx")
            fig, ax = plt.subplots(figsize=(10, 6))
            tab = Table(data,
                        index_col="landscapes",
                        textprops={"ha": "center", "fontsize": 9},
                        row_dividers=False,
                        footer_divider=True,
                        column_definitions=column_definitions
                        )
            
            tab.columns["Ingolstadt_count"].set_facecolor("#f0f0f0")
            tab.columns["Lausitz-Spreewald_count"].set_facecolor("#f0f0f0")  
            
            plt.title(r"$\mathbf{Table\ " + str(i+2) + r"}$" + f"\n\nStatistical data for landscape suitability and energy type " + r"$\mathbf{" + str(energy) + r"}$", loc="left", fontsize=11)
            
            save_fn = f"X:/SmartArea/python/plots/tables/statistics_{energy}.png"
            self.check_existing_directory(save_fn)
            if save:
                plt.savefig(save_fn, dpi=self.dpi, bbox_inches="tight")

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


# results = ingo.mann_whitney_u_test()
# print(results)
# print(ingo.pairwise_comparison(landscapes=['rtl_wind', "rtl_pv"]))
# print(lauspree.pairwise_comparison(landscapes=['rtl_wind', "rtl_pv", "agr_wind"]))
# ingo.statistic_overview()
ingo.boxplot_landscapes()
ingo.create_statistics_table()
# ingo.mann_whitney_u_test()