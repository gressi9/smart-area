# -*- coding: utf-8 -*-
"""
Created on Tue Jun 25 11:14:45 2024

@author: gresshlu
"""

import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
import os
from typing import Dict, Optional
import plotly.express as px

plt.style.use('science')
sns.set_style("whitegrid", {'axes.grid' : True})

from class_cluster import Cluster

class Plot(Cluster):
    
    fontsizes_violin = {
        'ylabels': 16,
        'xticks': 16,
        'xlabel': 18,
        'legend': 16
    }
        
    color_wind: str = '#1B58E9' # blue color for wind
    color_pv: str = '#E9AC1A' # orange color for pv
    
    def __init__(self, filepaths: Dict[str, str], region: str, short: str, crs: str, outpaths: Dict[str, str], slices: Optional[Dict[str, np.ndarray]] = None):
        super().__init__(filepaths, region, short, crs, outpaths, slices=None)
        
    def plot(self, slice_name: str, language: str = 'en', save: bool = False) -> None:
        self.set_language(language)
        
        if slice_name == 'landscapes':
            self.label_set = 'plot_landscape'
            self.plot_landscapes(slice_name, save)
            
        if slice_name == 'energy_sources':
            self.plot_energy_sources(save)
              
    def plot_landscapes(self, slice_name: str = 'landscapes', save: bool = False) -> None:
        df_melted = self.melt_drop_na(slice_name)
        language = self.language
        # define landscape quality groups
        lq_groups = {
           'ALQ': [*self.landscapes_dict.values()][0:2],
           'SELQ': [*self.landscapes_dict.values()][2:8],
           'ELQ': [*self.landscapes_dict.values()][8:11]
        }
            
        lq_dfs = {}
        for group_name, values in lq_groups.items():
            lq_dfs[group_name] = [df_melted[df_melted['landscapes'].isin(values)]]
            
        #violin plot    
        for group_name, dfs in lq_dfs.items():
            for df in dfs:
                n_categories = len(dfs[0]['landscapes'].unique())
                fig_height = 2 + n_categories * 2
                
                fig, ax = plt.subplots(figsize=(10, fig_height))
                
                label_mapping = {
                'wind': 'Wind',  # Capitalize the first letter only
                'pv': 'PV'       # Make both letters uppercase
                }

                ax = sns.violinplot(data=df, x='values', y='landscapes',
                                    split=True, inner='quart', cut=0, density_norm='width', gap=0.15, linewidth=2,
                                    hue='energy', palette=[self.color_wind, self.color_pv], fill=True,
                                    bw_adjust=1, ax=ax)
                
                handles, labels = ax.get_legend_handles_labels()
                capitalized_labels = [label_mapping.get(label.lower(), label) for label in labels]  # Use label.lower() to handle any case mismatch
                ax.legend(handles, capitalized_labels, frameon=False, loc='center', bbox_to_anchor=(1.075, 0.5), ncols=1, fontsize=self.fontsizes_violin['legend'])

                translation_vars = {
                    'region': self.region,
                    'samplesize': self.samplesize
                }

                ax.set_title(self.translate(self.label_set, 'title', **translation_vars),
                             style='italic', weight='bold', loc='center', size=20, pad=15)

                ax.set_ylabel('')
                ax.set_xlabel(self.translations[self.language][self.label_set]['xlabel'], size=self.fontsizes_violin['xlabel'], labelpad=15)
                
                #set y  ticks
                ax.set_xticks(range(0, 110, 10))

                # Set y tick labels size
                ax.set_xticklabels(range(0, 110, 10), size=self.fontsizes_violin['xticks'])
                    
                counts = dfs[0].groupby(['energy', 'landscapes'])['landscapes'].value_counts()
                pv_counts = counts.loc['pv']
                wind_counts = counts.loc['wind']
                combined_counts = pd.concat([pv_counts, wind_counts], axis=1, keys=['pv', 'wind'])
                # Set tick labels outside the loop
                if language == 'de':
                    tick_labels = [f"{self.translations_landscapes[landscapes]}\n\n(n$_w$={combined_counts.loc[landscapes, 'wind']}, n$_p$$_v$={combined_counts.loc[landscapes, 'pv']})" for landscapes in df['landscapes'].unique()]
                elif language == 'en':
                    tick_labels = [f"{landscapes}\n\n(n$_w$={combined_counts.loc[landscapes, 'wind']}, n$_p$$_v$={combined_counts.loc[landscapes, 'pv']})" for landscapes in df['landscapes'].unique()]
                ax.set_yticks(ticks=range(len(tick_labels)))
                ax.set_yticklabels(tick_labels, size=self.fontsizes_violin['ylabels'])
                
                ax.tick_params(bottom=True, left=False)

                ax = sns.despine(left=True, bottom=True)
                
                
                # plt.legend(frameon=False, loc='center', bbox_to_anchor=(1.075, 0.5), ncols=1, fontsize=self.fontsizes_violin['legend'])
                
                # plt.tight_layout()
                
                save_fn = f"plots/charts/landscapes/{self.short}_{slice_name}_{group_name}_{self.language}.png"
                directory = os.path.dirname(save_fn)
                if not os.path.exists(directory):
                    os.makedirs(directory)
                if save:
                    plt.savefig(save_fn, dpi=self.dpi)
                                        
                plt.show()
                
                plt.close(fig)

    def plot_energy_sources(self, save: bool = False) -> None:
        
        df = self.df_melted.groupby(['field', 'energy_sources', 'values']).size().reset_index(name='count')
        
        print(self.df_sliced.iloc[:, 5:10])
        
        print(df)
        
        # Group the data by 'field' and 'energy_source'
        grouped_by_field = df.groupby(['field', 'energy_sources'])
        
        # Calculate the share of 'Ja' values within each group
        share_by_field = grouped_by_field['values'].apply(lambda x: (x == 'Ja').mean()*100).reset_index(name='share')
        
        share_by_field['energy_sources'] = pd.Categorical(share_by_field['energy_sources'], ['coal', 'gas', 'oil', 'nuclear power', 'wind energy', 'solar energy', 'hydropower', 'geothermal energy', 'biomass'])
        share_by_field.sort_values(['energy_sources'], inplace=True)
        
        print(share_by_field)
        
        # Group the data by 'energy_source'
        grouped_by_source = df.groupby('energy_sources')
        
        # Calculate the summed share of 'Ja' values for each energy source
        share_by_source = grouped_by_source['values'].apply(lambda x: (x == 'Ja').mean()*100).reset_index(name='share')
            
        share_by_source['energy_sources'] = pd.Categorical(share_by_source['energy_sources'], ['coal', 'gas', 'oil', 'nuclear power', 'wind energy', 'solar energy', 'hydropower', 'geothermal energy', 'biomass'])
        share_by_source.sort_values(['energy_sources'], inplace=True)
        
        print(share_by_source)
        
        # sources = share_by_field['energy_sources'].unique().tolist()
        # fields = share_by_field['field'].unique()

        fig = px.line_polar(share_by_source, r='share', theta='energy_sources', line_close=True,
                            template='none',
                            start_angle=90,
                            range_r=[0,100],
                            title=f'Energy sources for {self.region}')
        
        fig.update_traces(fill='toself')
        
        if save:
            fig.write_image(f'plots/energy_sources_{self.short}.jpg')    

        fig.show(renderer='jpg')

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
lauspree = Plot(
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
ingo = Plot(
    filepaths = filepaths_ingo,
    region = 'Ingolstadt',
    short = 'ingo',
    crs = 'epsg:25832',
    outpaths = outpaths_ingo
    )

# lauspree.plot(slice_name='landscapes', language='de', save=False)
# ingo.plot(slice_name='landscapes', language='de', save=True)

