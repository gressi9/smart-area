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
import textwrap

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
           
   
    
    
    def selection(self, direction: str = ['up', 'down'], LQ: list[str] = None, LS: list[str] = None, AC: list[str] = None, all: str = 'all') -> List[str]:
        
        ls_selection = []
        lq_selection = []
        ac_selection = []
        all_LQ = self.lq_df['LQ_TEXT'].unique().tolist()
        LQ_acceptable = [i for i in all_LQ if i != 'EXC']
        all_LS = self.lq_df['LS_TEXT'].unique().tolist()
        LS_acceptable = [i for i in all_LS if i != 'TEX' or i != 'MIL']
        all_AC = self.lq_df['AREA_CODE'].unique().tolist()
        AC_acceptable = [i for i in all_AC if i < 9000]
        
        # Man braucht hier gar nicht 3 Listen, es würde auch eine reichen, die dann durch die drei durchiteriert wird
        
        if all != None:
            if all != 'all':
                raise ValueError (f"Invalid value for all: {all}.\n\nExpected one of {['all', None]}.")
        
        if LQ != None:
            for i in LQ:           
                if i not in LQ_acceptable:
                    if i != 'LQ':
                        if i == 'EXC':
                            raise ValueError (f"Invalid value for LQ: {LQ}.\n\nExpected one of {LQ_acceptable} or ['LQ'] or 'None'")
        
        if LS != None:
            for i in LS:    
                if i not in LS_acceptable:
                    if i != 'LS':
                            raise ValueError (f"Invalid value for LS: {LS}.\n\nExpected one of {[*self.lq_df['LS_TEXT'].unique()]} or ['all']")
                
        if AC != None:
            for i in AC:
                if i not in AC_acceptable:
                    if i != 'all':
                        if int(i) >= 9000:
                            raise ValueError (f"Invalid value for AC: {AC}. \n\nExpected one of {AC_acceptable} or ['all']")
             
        if LQ is None and LS is None and AC is None:
            if all != all:
                raise ValueError (f"No selection made.\n\nExpected one of {LQ_acceptable} for LQ \nand/or one of {LS_acceptable} for LS\nand/or one of {AC_acceptable} \nTo select all: all = 'all'")
        
        
        
        
        if direction == 'down':
            if LQ is not None:
                if all == "all":
                    for i in LQ:
                        if i == 'LQ':
                            lq_selection.append(i)
                            for q in [*self.lq_dict.keys()]:
                                if q != 'EXC':
                                    lq_selection.append(q)
                                    for s in [*self.lq_dict[q].keys()]:
                                        ls_selection.append(s)    
                                        for a in [*self.lq_dict[q][s].keys()]:
                                            ac_selection.append(a)               
                        else:
                            for i in LQ:
                                lq_selection.append(i)
                                for s in [*self.lq_dict[i].keys()]:
                                    ls_selection.append(s)
                                    for a in [*self.lq_dict[i][s].keys()]:
                                        ac_selection.append(a)
                else:
                    for i in LQ:
                        lq_selection.append(i)
            
            if LS is not None:
                for i in LS:
                    if i == 'LS':
                        if all == 'all':
                            for q in [*self.lq_dict.keys()]:
                                if q != 'EXC':
                                    for s in [*self.lq_dict[q].keys()]:
                                        ls_selection.append(s)    
                                        for a in [*self.lq_dict[q][s].keys()]:
                                            ac_selection.append(a) 
                        else:
                            for q in [*self.lq_dict.keys()]:
                                if q != 'EXC':
                                    for s in [*self.lq_dict[q].keys()]:
                                        ls_selection.append(s)
                    else:
                        if all == 'all':
                            ls_selection.append(i)
                            for q in [*self.lq_dict.keys()]:
                                if q != 'EXC':
                                    if i in [*self.lq_dict[q]]:                                    
                                        for a in [*self.lq_dict[q][i].keys()]:
                                            ac_selection.append(a) 
                        else:
                            ls_selection.append(i)
                        
            if AC is not None:
                for a in AC:
                    ac_selection.append(a)
                    
        if direction == 'up':
            if LQ is not None:
                if all == "all":
                    for i in LQ:
                        if i == 'LQ':
                            lq_selection.append(i)
                            for q in [*self.lq_dict.keys()]:
                                if q != 'EXC':
                                    lq_selection.append(q)
                                    for s in [*self.lq_dict[q].keys()]:
                                        ls_selection.append(s)              
                        else:
                            for i in LQ:
                                lq_selection.append(i)
            
            if LS is not None:
                for i in LS:
                    if i == 'LS':
                        for q in [*self.lq_dict.keys()]:
                            if q != 'EXC':
                                lq_selection.append(q)
                                for s in [*self.lq_dict[q].keys()]:
                                    ls_selection.append(s)
                    else:
                        ls_selection.append(i)
                        for q in [*self.lq_dict.keys()]:
                            if i in [*self.lq_dict[q]]:
                                lq_selection.append(q)
                                
            lq_selection.append('LQ')
                        
        return lq_selection, ls_selection, ac_selection
    
            
    def start_plotting(self, LQ: list[str] = None, LS: list[str] = None, AC: list[str] = None, all: str = 'all', save: bool = False):
        print('Checking selection.')
        lq_list, ls_list, ac_list = self.selection(LQ,LS,AC,all)
        
        full = os.listdir(self.outpaths['full'])
        
        print(f"Check if shapefile LQ.shp already exists.")
        
        if "LQ.shp" not in full:   
            print(False)
            print(f"LQ.shp doesn't exist.\n\n")
            
            answer = self.query_yes_no1(question='Do you want to create the files now?')
            
            if answer == True:
                print("self.create_all()")
                
            else:
                raise FileNotFoundError (f"Can't plot if shapefile for LQ doesn't exist.")
            
        else: 
            lq_shp = gpd.read_file(self.outpaths['full']+'LQ.shp')
                
        print("""Check complete 
              ------------------------------
              
              Start plotting""")

        #list_ac = list(str, [*self.lq_df['AREA_CODE']])
        for i in lq_list:
            if i == 'LQ':
                print('Plotting LQ')
                self.plotting(lq_shp, LQ_check = True)
            else:
                print(f"Plotting LQ {i}")
                temp_shp = lq_shp.loc[lq_shp['LQ_TEXT'] == i]
                self.plotting(temp_shp, LQ = i, LQ_check = True)
        for i in ls_list:
                print(f"Plotting LS {i}")               
                temp_shp = lq_shp.loc[lq_shp['LS_TEXT'] == i]
                self.plotting(temp_shp, LS = i)
        for i in ac_list:
                print(f"Plotting AREA_CODE {i}")
                temp_shp = lq_shp.loc[lq_shp['AREA_CODE'] == i]    
                self.plotting(temp_shp, AC=i)
                
        print('\n\nPlotting completed')
            
    def plot_shp(self, shp: gpd.GeoDataFrame) -> None:
        print('plotting')
        lw = 0
        row_color = 'pink'
        shp_ac = [*shp['AREA_CODE']]
        for acs in shp_ac:
            
            for lq in self.cc_dict:
                for ls in self.cc_dict[lq]:
                    for ac in self.cc_dict[lq][ls]:
                        if ac == acs:
                            row_color = self.cc_dict[lq][ls][ac]
                            row_shp = shp.loc[shp['AREA_CODE'] == acs] 
                            row_shp.plot(color=row_color, ax = self.ax, lw=lw, zorder=1)
                            handle = mpl.patches.Patch(color=row_color, lw=1, fill=True, label=textwrap.fill(self.ac_names_dict[int(ac)],width=25))
                            self.handles.append(handle)              

          
        
    def plotting(self, shp: gpd.GeoDataFrame, LQ: str = None, LS: str = None, AC: str = None
                 , LQ_check: bool = False, language: str = "de"):
        self.minval = None
        self.maxval = None              
        self.handles = []  # Reset handles at the start of each plot (otherwise the legend handles pile up for consecutive plot calls)
        self.handles_aoi = []
        self.set_language(language)
        start_time = time.perf_counter()

        #self.read_raster(energy)
        self.subplot()
        self.plot_shp(shp=shp)
        self.plot_aoi()
        self.plot_exc()
        self.add_legend(LQ=LQ_check)
        # plot raster as image
        

                
        # plot excluded areas and aoi shapefile
        
        
        # plot county boundaries (Landkreisgrenzen) if necessary
        # self.plot_aoi_county()
        
        # plot the wind energy suitability zones for wind energy in Lausitz-Spreewald
        #if energy == 'wind' and self.short == 'lauspree':
            #self.plot_wind_zones()
        
        # plot the excluded areas (built up areas, water bodies, relief)
        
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
        self.set_title(LQ = LQ, LS = LS, AC = AC)
        # add legend
        
                       
        # remove spines from map layout                            
        self.ax.spines[:].set_visible(False)
                
        #plt.tight_layout()
        
        #self.save_fig()
        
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
