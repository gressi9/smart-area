# -*- coding: utf-8 -*-
"""
Created on Wed Jun 26 15:05:14 2024

@author: gresshlu
"""
import seaborn as sns
import numpy as np
import rasterio as rio
from rasterio.plot import plotting_extent
import matplotlib.pyplot as plt
import time
import os
from typing import Dict, Union, Tuple

from class_maps import Maps

sns.set(font_scale=1.5, style="white")

class Maps_cluster(Maps):
    label_set = 'map_cluster'
    
    def __init__(self, filepaths: Dict[str, str], region: str, short: str, crs: str, crs_name: str, outpaths: Dict[str, str], slices=None):
        super().__init__(filepaths, region, short, crs, crs_name, outpaths, slices=None)
        
    def read_raster(self, cluster: str, energy: str, slice_name: str = 'landscapes', linkage: str = 'ward') -> Union[np.ndarray, Tuple[float, float, float, float], float, float]:
        if energy not in self.energy:
            raise ValueError (f"Invalid value for energy: {energy}.\n\nExpected one of {self.energy}")
        cluster_id_dict = self.get_cluster_ids(slice_name, linkage)
        cluster_list = [str(k) for k in cluster_id_dict.keys()]
        if cluster not in cluster_list:
            raise ValueError (f"Invalid value for cluster: {cluster}.\n\nExpected one of {cluster_list}")
          
        with rio.open(f"gis_export/{self.short}/survey/raster/raster_cluster/{self.short}_cluster{cluster}_{energy}_mean.tif") as src:
            self.raster = src.read(1)

        self.bounds = plotting_extent(src)
        self.maxval = np.nanmax(self.raster).astype(float)
        self.minval = np.nanmin(self.raster).astype(float)
        
        return self.raster, self.bounds, self.maxval, self.minval
    
    def set_title(self, cluster: str, energy: str, slice_name: str = 'landscapes', linkage: str = 'ward') -> None:
        language = self.language
        if energy not in self.energy:
            raise ValueError (f"Invalid value for energy: {energy}.\n\nExpected one of {self.energy}")
        if energy not in self.energy:
            raise ValueError (f"Invalid value for energy: {energy}.\n\nExpected one of {self.energy}")
        if energy == 'wind' and language == 'en':
            energy_name = 'wind energy'
        if energy == 'wind' and language == 'de':
            energy_name = 'Windenergie'
        if energy == 'pv' and language == 'en':
            energy_name = 'photovoltaic energy'
        if energy == 'pv' and language == 'de':
            energy_name = 'Freiflächenphotovoltaik'
        
        cluster_id_dict = self.get_cluster_ids(slice_name, linkage)

        n_cluster = len(cluster_id_dict[int(cluster)])
        
        cluster_name = str(int(cluster)+1)
        
        translation_vars = {
            'cluster_name': cluster_name,
            'n_cluster': n_cluster,
            'energy_name': energy_name,
            'region': self.region,
            'minval': self.minval,
            'maxval': self.maxval
        }
                
        # set a title for the plot
        self.ax.set_title(self.translate(self.label_set, 'title', **translation_vars),
                          weight='bold', loc='center', 
                          size=self.fontsizes_map['title'], pad=30)
        
    def save_fig(self, cluster: str, energy: str, save: bool = False):
        save_fn = f"plots/maps_cluster/{self.short}_{cluster}_{energy}_{self.language}.png"
        directory = os.path.dirname(save_fn)
        if not os.path.exists(directory):
            os.makedirs(directory)
        if save:
            plt.savefig(save_fn, dpi=self.dpi)
    
    def plot(self, cluster: str, energy: str, language: str = 'en', slice_name: str = 'landscapes', linkage: str = 'ward', save: bool = False):
        self.set_language(language)
        start_time = time.perf_counter()

        self.read_raster(cluster, energy)
        self.subplot()
        
        # plot raster as image
        self.plot_raster()
                
        # plot excluded areas and aoi shapefile
        self.plot_aoi()
        
        # plot county boundaries (Landkreisgrenzen) if necessary
        # self.plot_aoi_county()
        
        # plot the wind energy suitability zones for wind energy in Lausitz-Spreewald
        if energy == 'wind' and self.short == 'lauspree':
            self.plot_wind_zones()
        
        # plot the excluded areas (built up areas, water bodies, relief)
        self.plot_exc()
        # plot capital cities of counties
        self.plot_cities()
        
        # if energy == 'wind':
        #     self.plot_wea()
        
        # remove ticks and labels of map
        self.xy_labels_ticks()
        # add north arrow as image
        self.north_arrow()
        # add inset map with germany overview
        self.inset_map()
        # add colorbar
        self.colorbar()
        # add scalebar
        self.scalebar()
        # add crs annotation as text
        self.annotate_crs()
        # set title for plot
        self.set_title(cluster, energy)
        # add legend
        self.add_legend()
                       
        # remove spines from map layout                            
        self.ax.spines[:].set_visible(False)
                
        plt.tight_layout()
        
        self.save_fig(cluster, energy, save)
        
        plt.show()
        
        end_time = time.perf_counter()
        print(f"plot completed in {end_time - start_time:0.2f} seconds")

filepaths_lauspree = {
    'lq_table': 'X:/SmartArea/Tabellen/LQ_lauspree.xlsx',
    'shapes': 'X:/SmartArea/Shapes/lauspree/*.shp',
    'csv': 'X:/SmartArea/Tabellen/lauspree_complete.csv',
    'aoi': 'X:/SmartArea/python/gis_source/lauspree/aoi.shp',
    'aoi_county': 'X:/SmartArea/python/gis_source/lauspree/aoi_county.shp',
    'exc': 'X:/SmartArea/python/gis_export/lauspree/lq/shapes_lq/EXC.shp',
    'wind_zones': 'X:/SmartArea/python/gis_source/lauspree/wind_suitability_zone.shp',
    'wea': 'X:/SmartArea/python/gis_source/lauspree/wea.shp',
    'cities': 'X:/SmartArea/python/gis_source/lauspree/cities.shp',
    'raster_wind': 'X:/SmartArea/python/gis_export/lauspree/survey/raster/raster_final/lauspree_landscapes_wind_mean.tif',
    'raster_pv': 'X:/SmartArea/python/gis_export/lauspree/survey/raster/raster_final/lauspree_landscapes_pv_mean.tif'
    }
outpaths_lauspree = {
    'lq': 'X:/SmartArea/python/gis_export/lauspree/lq/shapes_lq/',
    'ls': 'X:/SmartArea/python/gis_export/lauspree/lq/shapes_ls/',
    'full': 'X:/SmartArea/python/gis_export/lauspree/lq/',
    'excel': 'X:/SmartArea/python/data_export/excel/',
    'shape': 'X:/SmartArea/python/gis_export/lauspree/survey/shapes/',
    'raster': 'X:/SmartArea/python/gis_export/lauspree/survey/raster/'
    }
lauspree = Maps_cluster(
    filepaths = filepaths_lauspree,
    region = 'Lausitz-Spreewald',
    short = 'lauspree',
    crs = 'epsg:25833',
    crs_name = 'ETRS 1989 UTM Zone 33N',
    outpaths = outpaths_lauspree
    )

filepaths_ingo = {
    'lq_table': 'X:/SmartArea/Tabellen/LQ_ingo.xlsx',
    'shapes': 'X:/SmartArea/Shapes/ingo/*.shp',
    'csv': 'X:/SmartArea/Tabellen/ingo_complete.csv',
    'aoi': 'X:/SmartArea/python/gis_source/ingo/aoi.shp',
    'aoi_county': 'X:/SmartArea/python/gis_source/ingo/aoi_county.shp',
    'exc': 'X:/SmartArea/python/gis_export/ingo/lq/shapes_lq/EXC.shp',
    'wind_zones': '', # no designated wind areas in Ingolstadt
    'wea': 'X:/SmartArea/python/gis_source/ingo/wea.shp',
    'cities': 'X:/SmartArea/python/gis_source/ingo/cities.shp',
    'raster_wind': 'X:/SmartArea/python/gis_export/ingo/survey/raster/raster_final/ingo_landscapes_wind_mean.tif',
    'raster_pv': 'X:/SmartArea/python/gis_export/ingo/survey/raster/raster_final/ingo_landscapes_pv_mean.tif'
    }
outpaths_ingo = {
    'lq': 'X:/SmartArea/python/gis_export/ingo/lq/shapes_lq/',
    'ls': 'X:/SmartArea/python/gis_export/ingo/lq/shapes_ls/',
    'full': 'X:/SmartArea/python/gis_export/ingo/lq/',
    'excel': 'X:/SmartArea/python/data_export/excel/',
    'shape': 'X:/SmartArea/python/gis_export/ingo/survey/shapes/',
    'raster': 'X:/SmartArea/python/gis_export/ingo/survey/raster/'
    }
ingo = Maps_cluster(
    filepaths = filepaths_ingo,
    region = 'Ingolstadt',
    short = 'ingo',
    crs = 'epsg:25832',
    crs_name = 'ETRS 1989 UTM Zone 32N',
    outpaths = outpaths_ingo
    )

# lauspree.plot(cluster='1', energy='pv', language='de')
