# -*- coding: utf-8 -*-
"""
Created on Fri Jun 28 15:32:05 2024

@author: gresshlu
"""

import seaborn as sns
from textwrap import wrap
import matplotlib.pyplot as plt
import pandas as pd
import time

sns.set(font_scale=1.5, style="white")

from class_maps import Maps

class Maps_subset_category(Maps):
    
    def __init__(self, category, category_name,
                 filepath, rasterpath,
                 shape_aoi, shape_aoi_county, shape_excl, shape_wind, shape_wea, shape_cities,
                 region, short, energy,
                 crs, crs_name
                 ):
        super().__init__(filepath, rasterpath,
                     shape_aoi, shape_aoi_county, shape_excl, shape_wind, shape_wea, shape_cities,
                     region, short, energy,
                     crs, crs_name
                     )
        self.category = category
        self.category_name = category_name
        
    def set_title(self, column='category'):
        self.load_data()
        self.subset_id(column)
        
        if self.short == 'lauspree':
            wrapper = 66
        if self.short == 'ingo':
            wrapper = 60
            
        # set a title for the plot
        n = self.n_subset[self.category]
        
        self.ax.set_title('\n'.join(wrap(f'Perspectives of {self.category_name} (n={n}) on the suitability of landscapes for {self.energy} energy in the {self.region} region', wrapper))
                          + f'\n(min={self.minval:0.2f}, max={self.maxval:0.2f})',
                          weight='bold', loc='center', 
                          size=self.fontsizes['title'], pad=30)
        
    def save_fig(self, save=None):
        if save:
            plt.savefig(f'plots/{self.short}_{self.category}_{self.energy}', dpi=self.dpi)
                
# initialise class objects for lauspree            
lauspree_csv = pd.read_csv('data_source/lauspree_complete.csv', sep=',', header=0, index_col=0)

category_dict_eng = {'Zivilgesellschaft': 'civil society',
                    'Interessenvertretung': 'interest groups',
                    'Kommunalpolitik': 'local politics',
                    'Kommunalverwaltung': 'municipal administration',
                    'Landesverwaltung': 'state administration',
                    'Landespolitik': 'state politics',
                    'Regionalpolitik': 'regional politics',
                    'Wirtschaft': 'economy'
                    }

lauspree_csv['attribute_2'] = lauspree_csv['attribute_2'].replace(category_dict_eng)

lauspree_category_names = lauspree_csv['attribute_2'].unique().tolist()

category_dict = {'Bürgerschaft': 'bs',
                    'Interessenvertretung': 'iv',
                    'Kommunalpolitik': 'kp',
                    'Kommunalverwaltung': 'kv',
                    'Landesverwaltung': 'lv',
                    'Landespolitik': 'lp',
                    'Regionalpolitik': 'rp',
                    'Wirtschaft': 'wi'
                    }

lauspree_csv = pd.read_csv('data_source/lauspree_complete.csv', sep=',', header=0, index_col=0)

lauspree_csv['attribute_2'] = lauspree_csv['attribute_2'].replace(category_dict)

lauspree_category_list = lauspree_csv['attribute_2'].unique().tolist()

lauspree_category_objects = []
for energy in ['Wind', 'PV']:
    for (category, category_name) in zip(lauspree_category_list, lauspree_category_names):
            lauspree_dict_category_data = {}
            lauspree_dict_category_data['category'] = category
            lauspree_dict_category_data['category_name'] = category_name
            lauspree_dict_category_data['filepath'] = 'data_source/lauspree_complete.csv'
            lauspree_dict_category_data['rasterpath'] = f'gis_export/lauspree/raster_subset/category/lauspree_{category}_{energy}_mean.tif'
            lauspree_dict_category_data['shape_aoi'] = 'gis_source/lauspree/aoi.shp'
            lauspree_dict_category_data['shape_aoi_county'] = 'gis_source/lauspree/aoi_county.shp'
            lauspree_dict_category_data['shape_excl'] = 'gis_source/lauspree/excl.shp'
            lauspree_dict_category_data['shape_wind'] = 'gis_source/lauspree/wind_suitability_zone.shp'
            lauspree_dict_category_data['shape_wea'] = 'gis_source/lauspree/wea.shp'
            lauspree_dict_category_data['shape_cities'] = 'gis_source/lauspree/cities.shp'
            lauspree_dict_category_data['region'] = 'Lusatia-Spreewald'
            lauspree_dict_category_data['short'] = 'lauspree'
            if energy == 'Wind':
                lauspree_dict_category_data['energy'] = 'wind'
            if energy == 'PV':
                lauspree_dict_category_data['energy'] = 'photovoltaic'
            lauspree_dict_category_data['crs'] = 'epsg:25833'
            lauspree_dict_category_data['crs_name'] = 'ETRS 1989 UTM Zone 33N'
            lauspree_category_objects.append(lauspree_dict_category_data)

for data in lauspree_category_objects:
    variable_name = f"lauspree_{data['category']}_{data['energy']}"
    exec(f"{variable_name} = Maps_subset_category(data['category'], data['category_name'], data['filepath'], data['rasterpath'], data['shape_aoi'], data['shape_aoi_county'], data['shape_excl'], data['shape_wind'], data['shape_wea'], data['shape_cities'], data['region'], data['short'], data['energy'], data['crs'], data['crs_name'])")
    
    

# initialise class objects for ingo            
ingo_csv = pd.read_csv('data_source/ingo_complete.csv', sep=',', header=0, index_col=0)

ingo_csv['attribute_2'] = ingo_csv['attribute_2'].replace(category_dict_eng)

ingo_category_names = ingo_csv['attribute_2'].unique().tolist()

ingo_csv = pd.read_csv('data_source/ingo_complete.csv', sep=',', header=0, index_col=0)

ingo_csv['attribute_2'] = ingo_csv['attribute_2'].replace(category_dict)

ingo_category_list = ingo_csv['attribute_2'].unique().tolist()

ingo_category_objects = []
for energy in ['Wind', 'PV']:
    for (category, category_name) in zip(ingo_category_list, ingo_category_names):
            ingo_dict_category_data = {}
            ingo_dict_category_data['category'] = category
            ingo_dict_category_data['category_name'] = category_name
            ingo_dict_category_data['filepath'] = 'data_source/ingo_complete.csv'
            ingo_dict_category_data['rasterpath'] = f'gis_export/ingo/raster_subset/category/ingo_{category}_{energy}_mean.tif'
            ingo_dict_category_data['shape_aoi'] = 'gis_source/ingo/aoi.shp'
            ingo_dict_category_data['shape_aoi_county'] = 'gis_source/ingo/aoi_county.shp'
            ingo_dict_category_data['shape_excl'] = 'gis_source/ingo/excl.shp'
            ingo_dict_category_data['shape_wind'] = 'gis_source/ingo/wind_suitability_zone.shp'
            ingo_dict_category_data['shape_wea'] = 'gis_source/ingo/wea.shp'
            ingo_dict_category_data['shape_cities'] = 'gis_source/ingo/cities.shp'
            ingo_dict_category_data['region'] = 'Ingolstadt'
            ingo_dict_category_data['short'] = 'ingo'
            if energy == 'Wind':
                ingo_dict_category_data['energy'] = 'wind'
            if energy == 'PV':
                ingo_dict_category_data['energy'] = 'photovoltaic'
            ingo_dict_category_data['crs'] = 'epsg:25832'
            ingo_dict_category_data['crs_name'] = 'ETRS 1989 UTM Zone 32N'
            ingo_category_objects.append(ingo_dict_category_data)

for data in ingo_category_objects:
    variable_name = f"ingo_{data['category']}_{data['energy']}"
    exec(f"{variable_name} = Maps_subset_category(data['category'], data['category_name'], data['filepath'], data['rasterpath'], data['shape_aoi'], data['shape_aoi_county'], data['shape_excl'], data['shape_wind'], data['shape_wea'], data['shape_cities'], data['region'], data['short'], data['energy'], data['crs'], data['crs_name'])")
    
    
energy_list = ['wind', 'photovoltaic']

start_ingo = time.perf_counter()
for energy in energy_list:
    for category in ingo_category_list:
        command = f'ingo_{category}_{energy}.plot(save=True)'
        exec(command)
end_ingo = time.perf_counter()
print(f'+++ all maps for ingo category completed in {end_ingo - start_ingo:0.2f} seconds +++')
        
start_lauspree = time.perf_counter()
for energy in energy_list:
    for category in lauspree_category_list:
        command = f'lauspree_{category}_{energy}.plot(save=True)'
        exec(command)
end_lauspree = time.perf_counter()
print(f'+++ all maps for lauspree category completed in {end_lauspree - start_lauspree:0.2f} seconds +++')





