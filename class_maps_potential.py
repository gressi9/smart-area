# -*- coding: utf-8 -*-
"""
Created on Wed Aug 21 11:49:21 2024

@author: gresshlu
"""

import seaborn as sns
import numpy as np
import rasterio as rio
from rasterio.plot import plotting_extent
import matplotlib.pyplot as plt
import time
import os
from typing import Dict, Union, Tuple, List
import geopandas as gpd
import matplotlib as mpl

from class_maps import Maps

sns.set(font_scale=1.5, style="white")

class Maps_potential(Maps):
    label_set = 'map_potential'
    
    def __init__(self, filepaths: Dict[str, str], region: str, short: str, crs: str, crs_name: str, outpaths: Dict[str, str], slices=None):
        super().__init__(filepaths, region, short, crs, crs_name, outpaths, slices=None)
    
    def get_area_codes(self, printer: bool = False) -> Dict[str, Dict[str, List[int]]]:
        area_code_columns = [x for x in self.lq_df.columns if x.startswith(tuple(self.energy))]
                
        area_codes = {
            e: {
                col: self.lq_df[self.lq_df[col].notnull()]['AREA_CODE'].unique().tolist() 
                for col in area_code_columns 
                if e in col
                } 
            for e in self.energy
        }
        
        if printer:
            print(f"Area codes for region {self.region}:\n\n{area_codes}\n")
        
        return area_codes
    
            
    def start_plotting(self, shp: list[str], energy: str, language: str = 'en', save: bool = False):
        full = os.listdir(self.outpaths['full'])
        
        print(f"Check if shapefiles for {shp} already exists.")
        not_created = 0     	# Variable to count the shapefiles that have not yet been created
        if "LQ.shp" not in full:
            print(s)    
            print(False)
            print(f"LQ.shp doesn't exist.\n\n")
                        
        if not_created != 0:
            answer = self.query_yes_no1(question='Do you want to create all the files now?')
            #print(answer)
            
            if answer == True:
                print("self.create_all()")
                
            else:
                print("Can't start plotting without creating the needed shapefiles.")
                
        print("Check complete \nStart plotting")
        
    def plot_shp(self, shp):
        self.minval = None
        self.maxval = None
        language = "de"                  
        self.handles = []  # Reset handles at the start of each plot (otherwise the legend handles pile up for consecutive plot calls)
        self.set_language(language)
        start_time = time.perf_counter()

        #self.read_raster(energy)
        self.subplot()
        
        # plot raster as image
        self.plot_lq(shp=shp)

                
        # plot excluded areas and aoi shapefile
        self.plot_aoi()
        
        # plot county boundaries (Landkreisgrenzen) if necessary
        # self.plot_aoi_county()
        
        # plot the wind energy suitability zones for wind energy in Lausitz-Spreewald
        #if energy == 'wind' and self.short == 'lauspree':
            #self.plot_wind_zones()
        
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

        # add scalebar
        self.scalebar()
        # add crs annotation as text
        self.annotate_crs()
        
        # set title for plot
        #self.set_title(energy="wind")
        # add legend
        self.add_legend()
                       
        # remove spines from map layout                            
        self.ax.spines[:].set_visible(False)
                
        plt.tight_layout()
        
        #self.save_fig()
        
        plt.show()
        
        end_time = time.perf_counter()
        print(f"plot completed in {end_time - start_time:0.2f} seconds")
                
    
    def plot_lq(self, shp) -> None:
        lq = gpd.read_file(shp)
        lq = lq.to_crs(self.crs)
        color = 'blue'
        lw = 0
        alpha = 1
        lq.plot(color=color, lw=lw, alpha=alpha, ax=self.ax, zorder=4)
        handle = mpl.patches.Patch(color=color, lw=lw, fill=True, alpha=alpha, 
                                   label=self.translations[self.language]['map']['exc'])
        self.handles.append(handle)       
  
    
    def selection(self, LQ: str = None, LS: str = None, all: str = 'all') -> List[str]:
        
        shp_to_plot = []
        
        if all != None:
            if all != 'all':
                raise ValueError (f"Invalid value for all: {all}.\n\nExpected one of {['all', None]}.")
        
        if LQ not in [*ingo.lq_df['LQ_TEXT'].unique()]:
            if LQ != None:
                if LQ != 'LQ':
                    raise ValueError (f"Invalid value for LQ: {LQ}.\n\nExpected one of {[*ingo.lq_df['LQ_TEXT'].unique()]} or 'LQ' or 'None'")
        
        if LS not in [*ingo.lq_df['LS_TEXT'].unique()]:
            if LS != None:
                if LS != 'all':
                    raise ValueError (f"Invalid value for LS: {LS}.\n\nExpected one of {[*ingo.lq_df['LS_TEXT'].unique()]} or all")
        
        if LQ is not None and LS is not None:
            if LS not in self.lq_dict[LQ]:
                raise ValueError (f"Invalid value for LS: {LS}.\n\nExpected one of {[*self.lq_dict[LQ].keys()]} for {LQ}")
            
        if LQ is None and LS is None:
            raise ValueError (f"No input for LQ and LS.\n\nExpected one of {[*ingo.lq_df['LQ_TEXT'].unique()]} for LQ \nand/or one of {[*ingo.lq_df['LS_TEXT'].unique()]} for LS")
        
        
        
        if LQ is not None:
            if all != "all":
                if LQ == 'LQ':
                    shp_to_plot.append(LQ)
                    
            else:
                if LQ == 'LQ':
                    shp_to_plot.append(LQ)
                    for q in [*ingo.lq_dict.keys()]:
                        shp_to_plot.append(q)
                        for s in [*ingo.lq_dict[q].keys()]:
                            shp_to_plot.append(s)                   
                else:
                    shp_to_plot.append(LQ)
                    for s in [*ingo.lq_dict[LQ].keys()]:
                        shp_to_plot.append(s)
                        
        return shp_to_plot
    
    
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
lauspree = Maps_potential(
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
ingo = Maps_potential(
    filepaths = filepaths_ingo,
    region = 'Ingolstadt',
    short = 'ingo',
    crs = 'epsg:25832',
    crs_name = 'ETRS 1989 UTM Zone 32N',
    outpaths = outpaths_ingo
    )
