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
    
    def plotting(self, shp, energy:str, save: bool = False):
            plt.shp()
            plot_naked(self, energy, save)
    
    def plot_shp(self, LQ: str, LS: str, energy: str, save: bool = False, all: str = 'all'):
        
        if all != None:
            if all != 'all':
                raise ValueError (f"Invalid value for all: {all}.\n\nExpected one of {['all', None]}.")
        
        if LQ not in [*ingo.lq_df['LQ_TEXT'].unique()]:
            if LQ != None:
                if LQ != 'LQ':
                    raise ValueError (f"Invalid value for LQ: {LQ}.\n\nExpected one of {[*ingo.lq_df['LQ_TEXT'].unique()]} or 'LQ' or 'None'")
        
        if LS not in [*ingo.lq_df['LS_TEXT'].unique()]:
            if LS != None:
                raise ValueError (f"Invalid value for LS: {LS}.\n\nExpected one of {[*ingo.lq_df['LS_TEXT'].unique()]} or 'LQ' or 'None'")
        
        if LQ is not None and LS is not None:
            if LS not in self.lq_dict[LQ]:
                raise ValueError (f"Invalid value for LS: {LS}.\n\nExpected one of {[*self.lq_dict[LQ].keys()]} for {LQ}")
            
        if LQ is None and LS is None:
            raise ValueError (f"No input for LQ and LS.\n\nExpected one of {[*ingo.lq_df['LQ_TEXT'].unique()]} for LQ \nand/or one of {[*ingo.lq_df['LS_TEXT'].unique()]} for LS")
        
        
        
        if LQ is not None:
            if all != "all":
                if LQ == 'LQ':
                    print('Hier sollte das LQ-Shapefile geplottet werden.')
                    print(f"plotting {LQ}")
                    
            else:
                if LQ == 'LQ':
                    print('Hier sollten dann alle Shapefiles geplottet werden')
                    print(f"plotting {LQ}")
                    for q in [*ingo.lq_dict.keys()]:
                            print(f"plotting {q}")
                            for s in [*ingo.lq_dict[q].keys()]:
                                print(f"plotting {s}")                   
                else:
                    print('Hier sollten dann alle Shapefiles der ausgewählten LQ geplottet werden')
                    print(f"plotting {LQ}")
                    for s in [*ingo.lq_dict[LQ].keys()]:
                        print(f"plotting {s}")
                    
                
        if LS is not None and LQ is None:
            print('Hier sollten alle LS, die eingegeben wurden, geplottet werden')
            
        # Fehlt: wenn nur all einen Wert hat, passiert nichts und es gibt eine Fehlermeldung
        #        wenn LS und LQ einen Wert haben, soll einfach beides geplottet werden
        #        wenn LS und LQ einen Wert haben, und all "all" ist, dann sollen folgende shp-files geplottet werden: gewählte LQ, alle LS der LQ, alle gewählte LS
        #        wenn für LQ "LQ" gewählt wird und LS einen Input hat, das selbe wie drüber nur mit dem gesamten LQ anstatt nur einer LQ
        #        wenn LQ "LQ" ist und "all" gewählt wird, dann werden alle Shapefiles geplottet
        
    
    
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
