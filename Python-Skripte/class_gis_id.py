# -*- coding: utf-8 -*-
"""
Created on Tue May 28 18:34:52 2024

@author: gresshlu
"""


import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import time
from textwrap import wrap

sns.set(font_scale=1.5, style="white")

# plt.style.use('science')

from class_gis import Maps

class Maps_id(Maps):
    
    dpi = 1200
    
    def __init__(self, id_nr, filepath, shape_aoi, shape_aoi_county, shape_excl, shape_wind, shape_wea, shape_cities, region, short, energy, crs, crs_name, csv_fp):
        super().__init__(filepath, shape_aoi, shape_aoi_county, shape_excl, shape_wind, shape_wea, shape_cities, region, short, energy, crs, crs_name, csv_fp)
        # add ID Number for this class
        self.id_nr = id_nr
        
    def set_title(self):
        # set a title for the plot
        self.ax.set_title('\n'.join(wrap(f'Stakeholder perspective (ID{self.id_nr}) on the suitability of landscapes for {self.energy}\nin the {self.region} region', 60))
                          + f'\n(min = {self.minval:0.2f}, max = {self.maxval:0.2f})',
                          weight='bold', loc='center', 
                          size=self.fontsizes['title'], pad=30)
        
    def save_fig(self, save=None):
        if save:
            plt.savefig(f'plots/{self.short}{self.id_nr}_{self.energy}', dpi=self.dpi)

    def plot(self, cb_orientation, save=None):
        start_time = time.perf_counter()

        self.read_raster()
        self.subplot()
        
        # plot raster as image
        self.plot_raster()
                
        # plot excluded areas and aoi shapefile
        self.plot_aoi()
        
        # plot county boundaries (Landkreisgrenzen) if necessary
        # self.plot_aoi_county()
        
        # plot the wind energy suitability zones for wind energy in Lusatia-Spreewald
        if self.energy == 'wind' and self.short == 'lauspree':
            self.plot_wind()
        
        # plot the excluded areas (built up areas, water bodies, relief)
        self.plot_excl()
        # plot capital cities of counties
        self.plot_cities()
        
        # if self.energy == 'wind':
        #     self.plot_wea()
        
        # remove ticks and labels of map
        self.xy_labels_ticks()
        # add north arrow as image
        self.north_arrow()
        # add inset map with germany overview
        self.inset_map()
        # add colorbar
        self.colorbar(cb_orientation)
        # add scalebar
        self.scalebar()
        # add crs annotation as text
        self.crs_annotate()
        # set title for plot
        self.set_title()
        # add legend
        self.add_legend()
                       
                        
        # remove spines from map layout                            
        self.ax.spines[:].set_visible(False)
                
        plt.tight_layout()
        
        self.save_fig(save)
        
        end_time = time.perf_counter()
        print(f'plot completed in {end_time - start_time:0.2f} seconds')
        
# initialise class objects for lauspree
lauspree_csv = pd.read_csv('data_source/lauspree_complete.csv', sep=',', header=0, index_col=0)

lauspree_id_list = lauspree_csv.index.to_list()

lauspree_id_list = [str(k) for k in lauspree_id_list]

lauspree_id_objects = []
for energy in ['Wind', 'PV']:
    for i in lauspree_id_list:   
        lauspree_dict_id_data = {}
        lauspree_dict_id_data['id_nr'] = i
        lauspree_dict_id_data['filepath'] = f'gis_export/lauspree/raster_id/lauspree_ID{i}_{energy}_mean.tif'
        lauspree_dict_id_data['shape_aoi'] = 'gis_source/lauspree/aoi.shp'
        lauspree_dict_id_data['shape_aoi_county'] = 'gis_source/lauspree/aoi_county.shp'
        lauspree_dict_id_data['shape_excl'] = 'gis_source/lauspree/excl.shp'
        lauspree_dict_id_data['shape_wind'] = 'gis_source/lauspree/wind_suitability_zone.shp'
        lauspree_dict_id_data['shape_wea'] = 'gis_source/lauspree/wea.shp'
        lauspree_dict_id_data['shape_cities'] = 'gis_source/lauspree/cities.shp'
        lauspree_dict_id_data['region'] = 'Lusatia-Spreewald'
        lauspree_dict_id_data['short'] = 'lauspree'
        if energy == 'Wind':
            lauspree_dict_id_data['energy'] = 'wind'
        if energy == 'PV':
            lauspree_dict_id_data['energy'] = 'photovoltaic'
        lauspree_dict_id_data['crs'] = 'epsg:25833'
        lauspree_dict_id_data['crs_name'] = 'ETRS 1989 UTM Zone 33N'
        lauspree_dict_id_data['csv_fp'] = 'data_source/lauspree_complete.csv'
        lauspree_id_objects.append(lauspree_dict_id_data)

for data in lauspree_id_objects:
    variable_name = f"lauspree{data['id_nr']}_{data['energy']}"
    exec(f"{variable_name} = Maps_id(data['id_nr'], data['filepath'], data['shape_aoi'], data['shape_aoi_county'], data['shape_excl'], data['shape_wind'], data['shape_wea'], data['shape_cities'], data['region'], data['short'], data['energy'], data['crs'], data['crs_name'], data['csv_fp'])")

# initialise class objects for ingo

ingo_csv = pd.read_csv('data_source/ingo_complete.csv', sep=',', header=0, index_col=0)

ingo_id_list = ingo_csv.index.to_list()

ingo_id_list = [str(k) for k in ingo_id_list]

ingo_id_objects = []

for energy in ['Wind', 'PV']:
    for i in ingo_id_list:
        ingo_dict_id_data = {}
        ingo_dict_id_data['id_nr'] = i
        ingo_dict_id_data['filepath'] = f'gis_export/ingo/raster_id/ingo_ID{i}_{energy}_mean.tif'
        ingo_dict_id_data['shape_aoi'] = 'gis_source/ingo/aoi.shp'
        ingo_dict_id_data['shape_aoi_county'] = 'gis_source/ingo/aoi_county.shp'
        ingo_dict_id_data['shape_excl'] = 'gis_source/ingo/excl.shp'
        ingo_dict_id_data['shape_wind'] = ''
        ingo_dict_id_data['shape_wea'] = 'gis_source/ingo/wea.shp'
        ingo_dict_id_data['shape_cities'] = 'gis_source/ingo/cities.shp'
        ingo_dict_id_data['region'] = 'Ingolstadt'
        ingo_dict_id_data['short'] = 'ingo'
        if energy == 'Wind':
            ingo_dict_id_data['energy'] = 'wind'
        if energy == 'PV':
            ingo_dict_id_data['energy'] = 'photovoltaic'
        ingo_dict_id_data['crs'] = 'epsg:25832'
        ingo_dict_id_data['crs_name'] = 'ETRS 1989 UTM Zone 32N'
        ingo_dict_id_data['csv_fp'] = 'data_source/ingo_complete.csv'
        ingo_id_objects.append(ingo_dict_id_data)
        
for data in ingo_id_objects:
    variable_name = f"ingo{data['id_nr']}_{data['energy']}"
    exec(f"{variable_name} = Maps_id(data['id_nr'], data['filepath'], data['shape_aoi'], data['shape_aoi_county'], data['shape_excl'], data['shape_wind'], data['shape_wea'], data['shape_cities'], data['region'], data['short'], data['energy'], data['crs'], data['crs_name'], data['csv_fp'])")


# ingo52_wind.plot('horizontal', save=False)

lauspree71_wind.plot_naked(save=False)