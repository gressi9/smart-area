# -*- coding: utf-8 -*-
"""
Created on Mon Aug 26 15:38:30 2024

@author: gresshlu
"""

import geopandas as gpd # type: ignore
import pandas as pd
import time
import glob
import os
from typing import Dict, List, Optional

from translate import Translate

class LQ(Translate):
    
    energy: List[str] = ['wind', 'pv']
    
    def __init__(self, filepaths: Dict[str, str], region: str, short: str, crs: str, outpaths: Dict[str, str]):
        super().__init__(filepaths)
        self.region = region
        self.short = short
        self.crs = crs
        self.outpaths = outpaths
        
        # Load the Excel data once in the constructor and fill the columns
        self.lq_df = self.read_xlsx()
        self.fill_columns()
        
        # Initialize lists for valid inputs once
        self.valid_ls = [*self.lq_df['LS_TEXT'].unique()]
        self.valid_lq = [*self.lq_df['LQ_TEXT'].unique()]
        self.valid_ac = [*self.lq_df['AREA_CODE'].unique()]
        
        # Initialize dicts once
        self.cc_dict = self.get_color_codes()
        self.lq_names_dict = self.create_lq_names_dict()
        self.ls_names_dict = self.create_ls_names_dict()
        self.ac_names_dict = self.create_ac_names_dict()
        
        # Initialize shape files list once
        self.shapes_list: List[str] = glob.glob(self.filepaths['shapes']) # change directory if necessary
        
        # Create the LQ dictionary once
        self.lq_dict = self.create_lq_dict()
        
    def read_xlsx(self) -> Optional[pd.DataFrame]:
        try:
            df = pd.read_excel(self.filepaths['lq_table'], header=0, usecols='A:P')
            return df
        except Exception as e:
            print(f"Error loading data: {e}")
            return None
                   
    def fill_columns(self, mindex: bool = False, printer: bool = False) -> None:
        columns_to_fill = ['Landschaftsqualitäten', 'LQ', 'LQ_TEXT', 'Landschaftsleistung', 'LS', 'LS_TEXT']
        self.lq_df[columns_to_fill] = self.lq_df[columns_to_fill].ffill() # forward fill the columns, assign the filled columns back to original df
        
        if printer:
            print(f"Filled Dataframe for region {self.region}:\n{self.lq_df}\n")
        
        # optional setting of a multiindex for the dataframe (is not necessary as of now for the next steps, can be used for a better overview of the table)
        if mindex:
            self.lq_df = self.lq_df.set_index(columns_to_fill)
            
    def get_area_codes_restriction(self, printer: bool = False) -> Dict[str, Dict[str, List[int]]]:
        area_code_columns = [x for x in self.lq_df.columns if x.startswith(tuple(self.energy))]
                
        area_codes = {
            e: {
                col.split('_')[-1]: self.lq_df[self.lq_df[col].notnull()]['AREA_CODE'].unique().tolist() 
                for col in area_code_columns 
                if e in col
                } 
            for e in self.energy
        }
     
        if printer:
            print(f"Area codes for region {self.region}:\n\n{area_codes}\n")
        
        return area_codes
    
    def create_lq_names_dict(self, printer: bool = False) -> Dict[str,str]:
        lq_names_dict = {}
        for lq in self.valid_lq:
            name = self.lq_df.loc[self.lq_df['LQ_TEXT'] == lq, 'Landschaftsqualitäten'].iloc[0]
            lq_names_dict[lq] = name
        
        if printer:
            print(f"Names for LQ from Table for region {self.region}: \n{lq_names_dict}\n")
        
        return lq_names_dict
    
    def create_ls_names_dict(self, printer: bool = False) -> Dict[str,str]:
        ls_names_dict = {}
        for ls in self.valid_ls:
            name = self.lq_df.loc[self.lq_df['LS_TEXT'] == ls, 'Landschaftsleistung'].iloc[0]
            ls_names_dict[ls] = name
        
        if printer:
            print(f"Names for LQ from Table for region {self.region}: \n{ls_names_dict}\n")
        
        return ls_names_dict
    
    def create_ac_names_dict(self, printer: bool = False) -> Dict[str,str]:
        ac_names_dict = {}
        for ac in self.valid_ac:
            name = self.lq_df.loc[self.lq_df['AREA_CODE'] == ac, 'AREA_TEXT'].iloc[0]
            ac_names_dict[ac] = name
        
        if printer:
            print(f"Names for LQ from Table for region {self.region}: \n{ac_names_dict}\n")
        
        return ac_names_dict
    
            
    def get_color_codes(self, printer: bool = False) -> Dict[str, Dict[str, Dict[int, str]]]:
        lq_list = self.lq_df['LQ_TEXT'].unique().tolist()
        ls_list = self.lq_df['LS_TEXT'].unique().tolist()
        area_codes = self.lq_df['AREA_CODE'].unique().tolist()
        color_codes_list = self.lq_df['COLOR_CODE'].astype(str).tolist()
        
        color_dict = {
            lq: {
                ls: {
                    ac: cc for ac in area_codes 
                    if ac in self.lq_df.loc[self.lq_df['LS_TEXT'] == ls, 'AREA_CODE'].unique().tolist() 
                    for cc in color_codes_list
                    if cc in self.lq_df.loc[self.lq_df['AREA_CODE'] == ac, 'COLOR_CODE'].tolist()
                    } 
                for ls in ls_list
                if ls in self.lq_df.loc[self.lq_df['LQ_TEXT'] == lq, 'LS_TEXT'].unique().tolist()
                } 
            for lq in lq_list
        }
        
        if printer == True:
            print(f"Extracted color codes from Table for region {self.region}: \n{color_dict}\n")
            
        return color_dict
    
    def create_lq_dict(self, printer: bool = False) -> Dict[str, Dict[str, Dict[int, str]]]:     
        lq_list = self.lq_df['LQ_TEXT'].unique().tolist()
        ls_list = self.lq_df['LS_TEXT'].unique().tolist()
        area_codes = self.lq_df['AREA_CODE'].unique().tolist()

        lq_dict = {
            lq: {
                ls: {
                    ac: shp for ac in area_codes 
                    if ac in self.lq_df.loc[self.lq_df['LS_TEXT'] == ls, 'AREA_CODE'].unique().tolist() 
                    for shp in self.shapes_list 
                    if str(ac) in shp
                    } 
                for ls in ls_list
                if ls in self.lq_df.loc[self.lq_df['LQ_TEXT'] == lq, 'LS_TEXT'].unique().tolist()
                } 
            for lq in lq_list
        }
        if printer:
            print(f"LQ Dictionary for region {self.region}:\n{lq_dict}\n")
        return lq_dict
    
    def create_ls(self, shapes_to_create: List[str] = None, save: bool = True, plotter: bool = True, silent: bool = False, overwrite: bool = False) -> None:
        if shapes_to_create and not set(shapes_to_create).issubset(self.valid_ls):
            invalid_shapes = [shape for shape in shapes_to_create if shape not in self.valid_ls]
            raise ValueError(f"Invalid shape(s): {', '.join(invalid_shapes)}. Valid shapes are: {', '.join(self.valid_ls)}.")
        
        for ls_dict in self.lq_dict.values():
            # If `shapes_to_create` is None, process all shapes
            # Otherwise, process only the shapes in `shapes_to_create`
            for ls, shape_dict in ls_dict.items():
                if shapes_to_create and ls not in shapes_to_create:
                    continue
                save_fn = f"{self.outpaths['ls']}{ls}.shp"
                title = f"{ls} in {self.region}"
                if not self.overwrite_check(save_fn, silent, overwrite):
                    shp = gpd.read_file(save_fn)
                    if plotter:
                        self.quick_plot("shape", shp, title)
                    continue
                
                print(f"Creating file {save_fn.split('/')[-1]}...")
                start_time = time.perf_counter()
                shp = gpd.pd.concat(
                    [gpd.read_file(filepath).to_crs(self.crs)
                    for filepath in shape_dict.values()]
                    )
                shp = shp.drop(columns=["Shape_Area", "Shape_Leng"])
                if plotter:
                    self.quick_plot("shape", shp, title)
                if save:
                    self.check_existing_directory(self.outpaths['ls'])
                    shp.to_file(save_fn, driver='ESRI Shapefile', mode='w')
                print(f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds")
                    
    def create_lq(self, shapes_to_create: List[str] = None, save: bool = True, plotter: bool = True, silent: bool = False, overwrite: bool = False) -> None:
        if shapes_to_create and not set(shapes_to_create).issubset(self.valid_lq):
            invalid_shapes = [shape for shape in shapes_to_create if shape not in self.valid_lq]
            raise ValueError(f"Invalid shape(s): {', '.join(invalid_shapes)}. Valid shapes are: {', '.join(self.valid_lq)}.")
                 
        for lq, ls_dict in self.lq_dict.items():
            # If `shapes_to_create` is None, process all shapes
            # Otherwise, process only the shapes in `shapes_to_create`
            if shapes_to_create and lq not in shapes_to_create:
                continue
            save_fn = f"{self.outpaths['lq']}{lq}.shp"
            title = f"{lq} in {self.region}"
            if not self.overwrite_check(save_fn, silent, overwrite):
                shp = gpd.read_file(save_fn)
                if plotter:
                    self.quick_plot("shape", shp, title)
                continue
            
            print(f"Creating file {save_fn.split('/')[-1]}...")
            start_time = time.perf_counter()
            shp = gpd.pd.concat(
                    [gpd.read_file(filepath).to_crs(self.crs) 
                     for shape_dict in ls_dict.values() 
                     for filepath in shape_dict.values()]
                    )
            shp = shp.drop(columns=["Shape_Area", "Shape_Leng"])
            if plotter:
                self.quick_plot("shape", shp, title)            
            if save:
                self.check_existing_directory(self.outpaths['lq'])
                shp.to_file(save_fn, driver='ESRI Shapefile', mode='w')
            print(f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds")
            
    def create_full_lq(self, save: bool = True, plotter: bool = True, silent: bool = False, overwrite: bool = False) -> None:
        save_fn = f"{self.outpaths['full']}LQ.shp"
        title = f"LQ for {self.region}"
        if not self.overwrite_check(save_fn, silent, overwrite):
            shp = gpd.read_file(save_fn)
            if plotter:
                self.quick_plot("shape", shp, title)
            return shp
        
        print(f"Creating file {save_fn.split('/')[-1]}...")
        start_time = time.perf_counter()
        shp = gpd.pd.concat([gpd.read_file(filepath).to_crs(self.crs)
                            for ls_dict in self.lq_dict.values() 
                            for shape_dict in ls_dict.values() 
                            for filepath in shape_dict.values() 
                            if 'EXC' not in filepath])
        shp = shp.drop(columns=["Shape_Area", "Shape_Leng"])
        if plotter:
            self.quick_plot("shape", shp, title)
        if save:
            self.check_existing_directory(self.outpaths['full'])
            shp.to_file(save_fn, driver='ESRI Shapefile', mode='w')
        print(f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds")
        return shp
        
    def create_all(self, save: bool = True, plotter: bool = False, silent: bool = True, overwrite: bool = False) -> None:
        start_time = time.perf_counter()
        self.create_ls(shapes_to_create=None, save=save, plotter=plotter, silent=silent, overwrite=overwrite)
        self.create_lq(shapes_to_create=None, save=save, plotter=plotter, silent=silent, overwrite=overwrite)
        self.create_full_lq(save, plotter, silent, overwrite)
        end_time = time.perf_counter()
        print(f"{self.short} completed in: {end_time - start_time:0.2f}s")

filepaths_lauspree = {
    'lq_table': 'X:/SmartArea/Tabellen/LQ_lauspree.xlsx',
    'shapes': 'X:/SmartArea/Shapes/lauspree/*.shp'
    }
outpaths_lauspree = {
    'lq': 'X:/SmartArea/python/gis_export/lauspree/lq/shapes_lq/',
    'ls': 'X:/SmartArea/python/gis_export/lauspree/lq/shapes_ls/',
    'full': 'X:/SmartArea/python/gis_export/lauspree/lq/'
    }
lauspree = LQ(
    filepaths = filepaths_lauspree,
    region = 'Lausitz-Spreewald',
    short = 'lauspree', 
    crs = 'epsg:25833', 
    outpaths = outpaths_lauspree
    )

filepaths_ingo = {
    'lq_table': 'X:/SmartArea/Tabellen/LQ_ingo.xlsx',
    'shapes': 'X:/SmartArea/Shapes/ingo/*.shp'
    }
outpaths_ingo = {
    'lq': 'X:/SmartArea/python/gis_export/ingo/lq/shapes_lq/',
    'ls': 'X:/SmartArea/python/gis_export/ingo/lq/shapes_ls/',
    'full': 'X:/SmartArea/python/gis_export/ingo/lq/'
    }
ingo = LQ(
    filepaths = filepaths_ingo,
    region = 'Ingolstadt',
    short = 'ingo',
    crs = 'epsg:25832',
    outpaths = outpaths_ingo
    )