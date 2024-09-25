# -*- coding: utf-8 -*-
"""
Created on Tue Jun 25 11:14:45 2024

@author: gresshlu
"""

import matplotlib.pyplot as plt
import seaborn as sns
from textwrap import wrap
import pandas as pd
import os
import plotly.express as px

plt.style.use('science')
sns.set_style("whitegrid", {'axes.grid' : True})

from class_data import Data

class Plot(Data):
    
    fontsizes = {'violin_ylabels': 16,
                 'violin_xticks': 16,
                 'violin_xlabel': 18,
                 'violin_legend': 16}
    
    dpi = 1200
    
    def __init__(self, filepath, region, short, gis_source, gis_export, crs, slices=None):
        super().__init__(filepath, region, short, slices=None)
        self.gis_source = gis_source
        self.gis_export = gis_export
        self.crs = crs
        
    def plot(self, slice_name, save=None):
        self.load_data()
        self.slice_data(slice_name)
        self.melt_data(slice_name)
        self.melt_drop_na(slice_name)
        
        if slice_name == 'landscapes':
            self.plot_landscapes(save)
            
        if slice_name == 'energy_sources':
            self.plot_energy_sources(save)
              
    def plot_landscapes(self, save=None):
       
        # define landscape quality groups
        lq_groups = {'ALQ': [*self.landscapes_dict.values()][0:2],
                     'SELQ': [*self.landscapes_dict.values()][2:8],
                     'ELQ': [*self.landscapes_dict.values()][8:11]}
            
        lq_dfs = {}
        for group_name, values in lq_groups.items():
            lq_dfs[group_name] = [self.df_melted[self.df_melted['landscapes'].isin(values)]]
            
        #violin plot    
        for group_name, dfs in lq_dfs.items():
            for df in dfs:
                n_categories = len(dfs[0]['landscapes'].unique())
                fig_height = 2 + n_categories * 2
                
                fig, ax = plt.subplots(figsize=(10, fig_height))

                ax = sns.violinplot(data=df, x='values', y='landscapes', hue='energy', split=True, inner='quart', cut=0, density_norm='width', gap=0.15, linewidth=2, palette=[self.color_wind, self.color_pv], fill=True, bw_adjust=1, ax=ax)
                                
                # i_categories = list(range(n_categories))
                # for i in i_categories:
                #     ax.hlines(y=i, xmin=-0.25, xmax=100.25, lw=2, color='black')

                ax.set_title('\n'.join(wrap(fr'Distribution of stakeholder perspectives on the suitability of landscapes for renewable energies in the {self.region} region', 90)),
                             style='italic', weight='bold', loc='center', size=20, pad=15)

                ax.set_ylabel('')
                ax.set_xlabel('suitability score of landscape service for renewable energies', size=self.fontsizes['violin_xlabel'], labelpad=15)
                
                #set y  ticks
                ax.set_xticks(range(0, 110, 10))

                # Set y tick labels size
                ax.set_xticklabels(range(0, 110, 10), size=self.fontsizes['violin_xticks'])
                
                if group_name == 'ALQ':
                    ax.text(-0.025, -0.0495, 'low', fontsize=self.fontsizes['violin_xticks'], fontstyle='italic', transform=ax.transAxes)
                    ax.text(1.0, -0.0495, 'high', fontsize=self.fontsizes['violin_xticks'], fontstyle='italic', transform=ax.transAxes)
                if group_name == 'SELQ':
                    ax.text(-0.025, -0.022, 'low', fontsize=self.fontsizes['violin_xticks'], fontstyle='italic', transform=ax.transAxes)
                    ax.text(1.0, -0.022, 'high', fontsize=self.fontsizes['violin_xticks'], fontstyle='italic', transform=ax.transAxes)
                if group_name == 'ELQ':
                    ax.text(-0.025, -0.035, 'low', fontsize=self.fontsizes['violin_xticks'], fontstyle='italic', transform=ax.transAxes)
                    ax.text(1.0, -0.035, 'high', fontsize=self.fontsizes['violin_xticks'], fontstyle='italic', transform=ax.transAxes)
                    
                counts = dfs[0].groupby(['energy', 'landscapes'])['landscapes'].value_counts()
                pv_counts = counts.loc['PV']
                wind_counts = counts.loc['Wind']
                combined_counts = pd.concat([pv_counts, wind_counts], axis=1, keys=['PV', 'Wind'])
                # Set tick labels outside the loop
                tick_labels = [f"{landscapes}\n\n(n$_w$={combined_counts.loc[landscapes, 'Wind']}, n$_p$$_v$={combined_counts.loc[landscapes, 'PV']})" for landscapes in df['landscapes'].unique()]
                ax.set_yticks(ticks=range(len(tick_labels)))
                ax.set_yticklabels(tick_labels, size=self.fontsizes['violin_ylabels'])
                
                ax.tick_params(bottom=True, left=False)

                ax = sns.despine(left=True, bottom=True)

                plt.legend(frameon=False, loc='center', bbox_to_anchor=(1.075, 0.5), ncols=1, fontsize=self.fontsizes['violin_legend'])
                
                # plt.tight_layout()

                # Create a directory for the plots if it doesn't already exist
                if not os.path.exists('plots'):
                    os.makedirs('plots')

                # Save the plot as a jpg file
                if save:
                    plt.savefig(f'plots/landscapes_{group_name}_{self.short}.jpg', bbox_inches='tight', dpi=1200)
                                        
                plt.show()
                
                plt.close(fig)
                                        
    def plot_energy_sources(self, save=None):
        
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
        

lauspree = Plot('data_source/lauspree_complete.csv', 'Lusatia-Spreewald', 'lauspree', 'gis_source/lauspree/', 'gis_export/lauspree/', 'EPSG:25833')
ingo = Plot('data_source/ingo_complete.csv', 'Ingolstadt', 'ingo', 'gis_source/ingo/', 'gis_export/ingo/', 'EPSG:25832')

lauspree.melt_data('landscapes')
lauspree.plot('landscapes')
