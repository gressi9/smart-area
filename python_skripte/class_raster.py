# -*- coding: utf-8 -*-
"""
Created on Tue Jun 25 15:46:02 2024

@author: gresshlu
"""

import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio import features
from rasterio import transform
import glob
import time
import os
from typing import Dict

from class_cluster import Cluster

class Raster(Cluster):
    
    def __init__(self, filepaths: Dict[str, str], region: str, short: str, crs: str, outpaths: Dict[str, str], slices=None):
        super().__init__(filepaths, region, short, crs, outpaths, slices=None)

    def gis_means (self, group: str, slice_name: str = 'landscapes', save: bool = False, printer: bool = False) -> pd.DataFrame:       
        df_melted = self.melt_data(slice_name)
                  
        df_melted[slice_name] = df_melted[slice_name].map(self.gis_dict) # re-map column names to short names (RTL, LAS...) for gis

        # drop attribute rows so only value rows are left
        columns_to_drop = [*self.attributes_dict.values()][1:6] 
        df_gis = df_melted.drop(columns_to_drop, axis=1)
        
        # group by columns
        groupby_cols = [slice_name, 'energy'] if group == 'landscapes' else ['ID', slice_name, 'energy']
        
        # Calculate means of the grouped columns
        grouped_means = df_gis.groupby(groupby_cols).mean()
       
        # Drop 'ID' if group is 'landscapes'
        if group == 'landscapes' and 'ID' in grouped_means.columns:
            grouped_means = grouped_means.drop('ID', axis=1)
        
        if save:
            if not os.path.exists(self.outpaths['excel']):
                os.makedirs(self.outpaths['excel'])
            grouped_means.to_excel(f"{self.outpaths['excel']}{self.short}_gis_means_{group}.xlsx")
        if printer:
            print(f"Mean suitability scores for landscapes by {group} in region {self.region}:\n{grouped_means}\n")
        
        return grouped_means
        
    def rasterize(self, group: str, slice_name: str = 'landscapes', overwrite: bool = False) -> None:        
        start_time = time.perf_counter()
        
        grouped_means = self.gis_means(group, slice_name)
        
        landscape_list = grouped_means.index.get_level_values('landscapes').unique().tolist()
        
        def create_raster(gdf, raster_fn, aoi, res, crs):
            xmin, ymin, xmax, ymax = aoi.total_bounds # get maximum outer bounds of region from aoi shapefile
            w = (xmax-xmin)//res
            h = (ymax-ymin)//res
    
            out_meta = {
                'driver': 'GTiff',
                'dtype': 'float32',
                'height': h,
                'width': w,
                'nodata': np.nan,
                'count': 1,
                'crs': crs,
                'transform': transform.from_bounds(xmin, ymin, xmax, ymax, w, h),
                'compress': 'lzw'
            }
    
            with rasterio.open(raster_fn, 'w+', **out_meta) as out:
                out_arr = out.read(1)
                shapes = ((geom,value) for geom, value in zip(gdf.geometry, gdf.val_mean))
                burned = features.rasterize(shapes=shapes, fill=0, out=out_arr, transform=out.transform)
                out.write_band(1, burned)
                
        id_list = grouped_means.index.get_level_values('ID').unique().tolist() if grouped_means.index.nlevels == 3 else []
     
        for landscape in landscape_list:
            for energy in self.energy:
                for i in id_list if id_list else [None]:
                    start_time_loop = time.perf_counter()
                    gdf = gpd.read_file(f"{self.outpaths['ls']}{landscape}.shp")
       
                    if 'val_mean' not in gdf.columns:  # check if field exists
                        gdf['val_mean'] = None  # initialize field, float, two decimals
                        gdf['val_mean'] = gdf['val_mean'].astype('float64')
                        gdf['val_mean'] = gdf['val_mean'].round(decimals=2)
                       
                    gdf['val_mean'] = grouped_means.xs((i, landscape, energy) if i else (landscape, energy)).iloc[0]
                    
                    if i:
                        shape_fn = f"{self.outpaths['shape']}shape_id/{self.short}_ID{str(i)}_{energy}_{landscape}.shp"
                        raster_fn = f"{self.outpaths['raster']}raster_id/single_value_raster/{self.short}_ID{str(i)}_{energy}_{landscape}.tif"
                    else:
                        shape_fn = f"{self.outpaths['shape']}shape_landscape/{self.short}_{energy}_{landscape}_mean.shp"
                        raster_fn = f"{self.outpaths['raster']}raster_landscape/{self.short}_{energy}_{landscape}_mean.tif"
                    
                    # Check if both the shapefile and raster already exist
                    if not overwrite and os.path.exists(shape_fn) and os.path.exists(raster_fn):
                        print(f"Files '{shape_fn}' and '{raster_fn}' already exist and overwrite is set to False. Skipping...")
                        continue
                    
                    # Ensure the directories exist before saving files
                    for out_fn in [shape_fn, raster_fn]:
                        directory = os.path.dirname(out_fn)
                        if not os.path.exists(directory):
                            os.makedirs(directory)
    
                    # Save the shapefile if it doesn't exist or overwrite is True
                    if overwrite or not os.path.exists(shape_fn):
                        gdf.to_file(shape_fn, driver='ESRI Shapefile', mode='w')
                        end_time_shape = time.perf_counter()
                        print(f"File '{shape_fn}' written to directory in {end_time_shape - start_time_loop:0.2f} seconds")
    
                    # Create and save the raster file if it doesn't exist or overwrite is True
                    if overwrite or not os.path.exists(raster_fn):
                        aoi = gpd.read_file(f"{self.filepaths['aoi']}")  # Load aoi shapefile
                        create_raster(gdf, raster_fn, aoi, 100, self.crs)
                        end_time_raster = time.perf_counter()
                        print(f"File '{raster_fn}' written to directory in {end_time_raster - start_time_loop:0.2f} seconds")
                                      
        end_time = time.perf_counter()    
        print(f'+++ rasterize for {group} in region {self.region} completed in {end_time - start_time:0.2f} seconds +++')

    def raster_mean(self, group: str, slice_name: str = 'landscapes') -> None:       
        start_time = time.perf_counter()
        
        raster_list = {}
        
        if group == 'landscapes':
            grouped_means = self.gis_means(group='landscapes', slice_name='landscapes')
            raster_list_landscapes = glob.glob(f"{self.outpaths['raster']}raster_landscape/*.tif")
            
            raster_dict_landscapes = {
                energy: [k for k in raster_list_landscapes if energy in k]
                for energy in self.energy
                }

            for energy, paths_list in raster_dict_landscapes.items():
                for path in paths_list:
                    start_time_loop = time.perf_counter()
                    
                    with rasterio.open(path) as src:
                        raster = src.read(1)
                        
                    # create empty list in dict 'raster_list' for energy '{PV: [x1, x2, ...], Wind: [y1, y2, ...] }    
                    if energy not in raster_list:
                        raster_list[energy] = []
                        
                    raster_list[energy].append(raster)
            
                out_mean = np.nanmean(raster_list[energy], axis=0)

                with rasterio.open(raster_dict_landscapes[energy][0]) as src:
                    meta = src.meta.copy()
                        
                # Write output file
                out_fn = f"{self.outpaths['raster']}raster_final/{self.short}_landscapes_{energy}_mean.tif"
                directory = os.path.dirname(out_fn)
                if not os.path.exists(directory):
                    os.makedirs(directory)

                with rasterio.open(out_fn, 'w+', **meta) as dst:
                    dst.write(out_mean.astype(rasterio.float32), 1)
                    
                end_time_loop = time.perf_counter()
                print(f"file '{out_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds\n")
                        
        if group == 'id':
            grouped_means = self.gis_means(group='id', slice_name='landscapes')
            id_list = [str(k) for k in grouped_means.index.get_level_values('ID').unique().tolist()]
            
            raster_list_id = glob.glob(f"{self.outpaths['raster']}raster_id/single_value_raster/*.tif")

            raster_dict_id = {
                int(key): {
                    energy: [k for k in raster_list_id if energy in k and key in k]
                    for energy in self.energy
                } for key in id_list
            }
            for i, energy_dict in raster_dict_id.items():
                for energy, paths_list in energy_dict.items():
                    for path in paths_list:
                        start_time_loop = time.perf_counter()
                        
                        with rasterio.open(path) as src:
                            raster = src.read(1)
                        
                        # create empty list in dict for energy '{PV: [x1, x2, ...], Wind: [y1, y2, ...] } if it not already exists   
                        if i not in raster_list:
                            raster_list[i] = {}
                        if energy not in raster_list[i]:
                            raster_list[i][energy] = []
                        raster_list[i][energy].append(raster)
                                
                    out_mean = np.nanmean(raster_list[i][energy], axis=0)
                        
                    with rasterio.open(raster_dict_id[i][energy][0]) as src:
                            meta = src.meta.copy()
                                                        
                    # Write output file
                    out_fn = f"{self.outpaths['raster']}raster_id/{self.short}_ID{i}_{energy}_mean.tif"
                    directory = os.path.dirname(out_fn)
                    if not os.path.exists(directory):
                        os.makedirs(directory)
                    
                    with rasterio.open(out_fn, 'w+', **meta) as dst:
                        dst.write(out_mean.astype(rasterio.float32), 1)
                        
                    end_time_loop = time.perf_counter()
                    print(f"file '{out_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds")
                    print()
                    
        end_time = time.perf_counter()    
        print(f'+++ raster mean for {group} in region {self.region} completed in {end_time - start_time:0.2f} seconds +++')
        
    def raster_mean_cluster(self, slice_name: str = 'landscapes', linkage:str = 'ward') -> None:
        raster_list_paths = glob.glob(f"{self.outpaths['raster']}raster_id/*.tif")
        cluster_id_dict = self.get_cluster_ids(slice_name, linkage)
        raster_dict_cluster = {}
        
        for cluster, id_list in cluster_id_dict.items():
            raster_dict_cluster[cluster] = {}
            for energy in self.energy:
                raster_dict_cluster[cluster][energy] = []
                for n in id_list:
                    raster_dict_cluster[cluster][energy].extend([k for k in raster_list_paths if energy in k and n in k])
            
        raster_list = {}
        
        for cluster, energy_dict in raster_dict_cluster.items():
            for energy, paths_list in energy_dict.items():
                for path in paths_list:
                    
                    start_time_loop = time.perf_counter()
                    
                    with rasterio.open(path) as src:
                        raster = src.read(1)
                    
                    if cluster not in raster_list:
                        raster_list[cluster] = {}
                    if energy not in raster_list[cluster]:
                        raster_list[cluster][energy] = []
                    raster_list[cluster][energy].append(raster)
                                
                out_mean = np.nanmean(raster_list[cluster][energy], axis=0)
                    
                with rasterio.open(raster_dict_cluster[cluster][energy][0]) as src:
                        meta = src.meta.copy()
                                                    
                # Write output file
                out_fn = f"{self.outpaths['raster']}raster_cluster/{self.short}_cluster{cluster}_{energy}_mean.tif"
                directory = os.path.dirname(out_fn)
                if not os.path.exists(directory):
                    os.makedirs(directory)
                with rasterio.open(out_fn, 'w+', **meta) as dst:
                    dst.write(out_mean.astype(rasterio.float32), 1)
                    
                end_time_loop = time.perf_counter()
                print(f"file '{out_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds\n")
                
    def raster_mean_subset(self, column: str, slice_name: str = 'landscapes') -> None:      
        raster_list_paths = glob.glob(f"{self.outpaths['raster']}raster_id/*.tif")
        subset_id_dict = self.subset_id(column)        
        raster_dict_subset = {}
        
        valid_columns = {'field', 'category'}
        if column not in valid_columns:
            raise ValueError (f"Invalid value for 'column': {column}\n\nExpected one of {valid_columns}")
        
        for subset, id_list in subset_id_dict.items():
            raster_dict_subset[subset] = {}
            for energy in self.energy:
                raster_dict_subset[subset][energy] = []
                for n in id_list:
                    raster_dict_subset[subset][energy].extend([k for k in raster_list_paths if energy in k and n in k])
        
        raster_list = {}
        
        for subset, energy_dict in raster_dict_subset.items():
            for energy, paths_list in energy_dict.items():
                for path in paths_list:
                    
                    start_time_loop = time.perf_counter()
                    
                    with rasterio.open(path) as src:
                        raster = src.read(1)
                    
                    if subset not in raster_list:
                        raster_list[subset] = {}
                    if energy not in raster_list[subset]:
                        raster_list[subset][energy] = []
                    raster_list[subset][energy].append(raster)
                                
                out_mean = np.nanmean(raster_list[subset][energy], axis=0)
                    
                with rasterio.open(raster_dict_subset[subset][energy][0]) as src:
                        meta = src.meta.copy()
                                                    
                # Write output file
                if column == 'field':
                    out_fn = f"{self.outpaths['raster']}raster_subset/field/{self.short}_{subset}_{energy}_mean.tif"
                    directory = os.path.dirname(out_fn)
                    if not os.path.exists(directory):
                        os.makedirs(directory)
                    with rasterio.open(out_fn, 'w+', **meta) as dst:
                        dst.write(out_mean.astype(rasterio.float32), 1)

                if column == 'category':
                    out_fn = f"{self.outpaths['raster']}raster_subset/category/{self.short}_{subset}_{energy}_mean.tif"
                    directory = os.path.dirname(out_fn)
                    if not os.path.exists(directory):
                        os.makedirs(directory)
                    with rasterio.open(out_fn, 'w+', **meta) as dst:
                        dst.write(out_mean.astype(rasterio.float32), 1)
                end_time_loop = time.perf_counter()
                print(f"file '{out_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds\n")

filepaths_lauspree = {
    'lq_table': 'X:/SmartArea/Tabellen/LQ_lauspree.xlsx',
    'shapes': 'X:/SmartArea/Shapes/lauspree/*.shp',
    'csv': 'X:/SmartArea/Tabellen/lauspree_complete.csv',
    'aoi': 'X:/SmartArea/python/gis_source/lauspree/aoi.shp'
    }
outpaths_lauspree = {
    'lq': 'X:/SmartArea/python/gis_export/lauspree/lq/shapes_lq/',
    'ls': 'X:/SmartArea/python/gis_export/lauspree/lq/shapes_ls/',
    'full': 'X:/SmartArea/python/gis_export/lauspree/lq/',
    'excel': 'X:/SmartArea/python/data_export/excel/',
    'shape': 'X:/SmartArea/python/gis_export/lauspree/survey/shapes/',
    'raster': 'X:/SmartArea/python/gis_export/lauspree/survey/raster/'
    }
lauspree = Raster(
    filepaths = filepaths_lauspree,
    region = 'Lausitz-Spreewald',
    short = 'lauspree',
    crs = 'epsg:25833',
    outpaths = outpaths_lauspree
    )

filepaths_ingo = {
    'lq_table': 'X:/SmartArea/Tabellen/LQ_ingo.xlsx',
    'shapes': 'X:/SmartArea/Shapes/ingo/*.shp',
    'csv': 'X:/SmartArea/Tabellen/ingo_complete.csv',
    'aoi': 'X:/SmartArea/python/gis_source/ingo/aoi.shp'
    }
outpaths_ingo = {
    'lq': 'X:/SmartArea/python/gis_export/ingo/lq/shapes_lq/',
    'ls': 'X:/SmartArea/python/gis_export/ingo/lq/shapes_ls/',
    'full': 'X:/SmartArea/python/gis_export/ingo/lq/',
    'excel': 'X:/SmartArea/python/data_export/excel/',
    'shape': 'X:/SmartArea/python/gis_export/ingo/survey/shapes/',
    'raster': 'X:/SmartArea/python/gis_export/ingo/survey/raster/'
    }
ingo = Raster(
    filepaths = filepaths_ingo,
    region = 'Ingolstadt',
    short = 'ingo',
    crs = 'epsg:25832',
    outpaths = outpaths_ingo
    )
