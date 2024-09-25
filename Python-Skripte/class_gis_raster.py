# -*- coding: utf-8 -*-
"""
Created on Tue Jun 25 15:46:02 2024

@author: gresshlu
"""

import numpy as np
import geopandas as gpd
import rasterio
from rasterio import features
from rasterio import transform
import glob
import time

from class_cluster import Cluster

class Gis_raster(Cluster):
    
    def __init__(self, filepath, region, short, gis_source, gis_export, crs, slices=None):
        super().__init__(filepath, region, short, slices=None)
        self.gis_source = gis_source
        self.gis_export = gis_export
        self.crs = crs
        self.grouped_means = None
        self.raster_dict_id = {}
        
    def gis_means (self, group, slice_name='landscapes'):
        self.load_data()
        self.slice_data(slice_name)
        self.melt_data(slice_name)
                  
        self.df_melted[slice_name] = self.df_melted[slice_name].map(self.gis_dict) # re-map column names to short names (RTL, LAS...) for gis
        
        # drop attribute rows so only value rows are left
        columns_to_drop = [*self.attributes_dict.values()][1:6] 
        df_gis = self.df_melted.drop(columns_to_drop, axis=1)
        
        # group by columns
        groupby_cols = [slice_name, 'energy'] if group == 'landscapes' else ['ID', slice_name, 'energy']
        
        # calculate mean of grouped columns
        self.grouped_means = df_gis.groupby(groupby_cols).mean().drop('ID', axis=1) if group == 'landscapes' else df_gis.groupby(groupby_cols).mean()
        
        # save file to excel
        filename = f'data_export/excel/{self.short}_grouped_means_{group}.xlsx'
        self.grouped_means.to_excel(filename)
        
        return self.grouped_means
        
    def rasterize(self, group, slice_name='landscapes'):
        self.load_data()
        self.slice_data(slice_name)
        self.melt_data(slice_name)
        self.gis_means(group, slice_name)
        
        start_time = time.perf_counter()
        
        landscape_list = self.grouped_means.index.get_level_values('landscapes').unique().tolist()
        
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
                
            id_list = self.grouped_means.index.get_level_values('ID').unique().tolist() if self.grouped_means.index.nlevels == 3 else []
         
            for landscape in landscape_list:
                for energy in self.energy_list:
                    for i in id_list if id_list else [None]:
                        start_time_loop = time.perf_counter()
                 
                        gdf = gpd.read_file(f'{self.gis_source}{landscape}.shp')
           
                        if 'val_mean' not in gdf.columns:  # check if field exists
                            gdf['val_mean'] = None  # initialize field, float, two decimals
                            gdf['val_mean'] = gdf['val_mean'].astype('float64')
                            gdf['val_mean'] = gdf['val_mean'].round(decimals=2)
                           
                        gdf['val_mean'] = self.grouped_means.xs((i, landscape, energy) if i else (landscape, energy)).iloc[0]
                        
                        if i:
                            shape_fn = f'{self.gis_export}shape_id/{self.short}_ID{str(i)}_{energy}_{landscape}.shp'
                            raster_fn = f'{self.gis_export}lauspree/raster_id/single_value_raster/{self.short}_ID{str(i)}_{energy}_{landscape}.tif'
                        else:
                            shape_fn = f'{self.gis_export}shape_landscape/{self.short}_{energy}_{landscape}_mean.shp'
                            raster_fn = f'{self.gis_export}raster_landscape/{self.short}_{energy}_{landscape}_mean.tif'

                        gdf.to_file(shape_fn, driver='ESRI Shapefile', mode='w')
                                       
                        aoi = gpd.read_file(f'{self.gis_source}aoi.shp') # load aoi shapefile
    
                        create_raster(gdf, raster_fn, aoi, 100, self.crs)
                            
                        end_time_loop = time.perf_counter()
                        print(f'file {raster_fn} written to directory in {end_time_loop - start_time_loop:0.2f} seconds')
                        print()
                        
        end_time = time.perf_counter()    
        print(f'+++ rasterize for {group} completed in {end_time - start_time:0.2f} seconds +++')

    def raster_mean(self, group, slice_name='landscapes'):
        self.load_data()
        self.slice_data(slice_name)
        self.melt_data(slice_name)
        self.gis_means(group, slice_name)
        
        start_time = time.perf_counter()
                    
        raster_list = {}
        
        if group == 'landscapes':
            raster_list_landscapes = glob.glob(f'gis_export/{self.short}/raster_landscape/*.tif')
            
            raster_dict_landscapes = {
                energy: [k for k in raster_list_landscapes if energy in k]
                for energy in self.energy_list}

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
                out_fn = f'{self.gis_export}{self.short}_landscapes_{energy}_mean.tif'
                with rasterio.open(out_fn, 'w+', **meta) as dst:
                    dst.write(out_mean.astype(rasterio.float32), 1)
                    
                end_time_loop = time.perf_counter()
                print(f'file {out_fn} written to directory in {end_time_loop - start_time_loop:0.2f} seconds')
                print()
                        
        if group == 'id':
            id_list = [str(k) for k in self.grouped_means.index.get_level_values('ID').unique().tolist()]
            
            raster_list_id = glob.glob(f'gis_export/{self.short}/raster_id/single_value_raster/*.tif')
            raster_dict_id = {
                int(key): {
                    energy: [k for k in raster_list_id if energy in k and key in k]
                    for energy in self.energy_list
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
                    out_fn = f'{self.gis_export}raster_id/{self.short}_ID{i}_{energy}_mean.tif'
                    with rasterio.open(out_fn, 'w+', **meta) as dst:
                        dst.write(out_mean.astype(rasterio.float32), 1)
                        
                    end_time_loop = time.perf_counter()
                    print(f'file {out_fn} written to directory in {end_time_loop - start_time_loop:0.2f} seconds')
                    print()
                    
        end_time = time.perf_counter()    
        print(f'+++ raster mean for {group} completed in {end_time - start_time:0.2f} seconds +++')
        
    def create_raster_dict_id(self, sub, linkage='ward', slice_name='landscapes'):
        self.load_data()
        self.slice_data(slice_name)
        self.melt_data(slice_name)
        self.cluster_data(slice_name)
        self.clustering(slice_name, linkage)
        self.get_cluster_ids(slice_name, linkage)

        raster_list_paths = glob.glob(f'{self.gis_export}raster_id/*.tif')
                        
        if sub == 'cluster':
            subset_id_dict = self.cluster_id_dict
        if sub == 'column':
            subset_id_dict = self.subset_id_dict
                 
        for subset, id_list in subset_id_dict.items():
            self.raster_dict_id[subset] = {}
            for energy in self.energy_list:
                self.raster_dict_id[subset][energy] = []
                for n in id_list:
                    self.raster_dict_id[subset][energy].extend([k for k in raster_list_paths if energy in k and n in k])
                    
        return self.raster_dict_id
        
    def raster_mean_cluster(self, sub, linkage='ward', slice_name='landscapes'):
        self.create_raster_dict_id(sub, linkage, slice_name)
        
        raster_list = {}
        
        for subset, energy_dict in self.raster_dict_id.items():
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
                    
                with rasterio.open(self.raster_dict_id[subset][energy][0]) as src:
                        meta = src.meta.copy()
                                                    
                # Write output file
                out_fn = f'{self.gis_export}raster_cluster/{self.short}_cluster{subset}_{energy}_mean.tif'
                with rasterio.open(out_fn, 'w+', **meta) as dst:
                    dst.write(out_mean.astype(rasterio.float32), 1)
                    
                end_time_loop = time.perf_counter()
                print(f'file {out_fn} written to directory in {end_time_loop - start_time_loop:0.2f} seconds')
                print()
                
    def raster_mean_subset(self, column, slice_name='landscapes'):
        self.load_data()
        self.slice_data(slice_name)
        self.melt_data(slice_name)
        self.subset_id(column)
        
        raster_list_subset = glob.glob(f'{self.gis_export}raster_id/*.tif')

        raster_list = {}
        
        raster_dict_subset = {}
        
        for subset, id_list in self.subset_id_dict.items():
            raster_dict_subset[subset] = {}
            for energy in self.energy_list:
                raster_dict_subset[subset][energy] = []
                for n in id_list:
                    raster_dict_subset[subset][energy].extend([k for k in raster_list_subset if energy in k and n in k])
        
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
                    out_fn = f'{self.gis_export}raster_subset/{self.short}_{subset}_{energy}_mean.tif'
                    with rasterio.open(out_fn, 'w+', **meta) as dst:
                        dst.write(out_mean.astype(rasterio.float32), 1)

                if column == 'category':
                    out_fn = f'{self.gis_export}raster_subset/category/{self.short}_{subset}_{energy}_mean.tif'
                    with rasterio.open(out_fn, 'w+', **meta) as dst:
                        dst.write(out_mean.astype(rasterio.float32), 1)
                end_time_loop = time.perf_counter()
                print(f'file {out_fn} written to directory in {end_time_loop - start_time_loop:0.2f} seconds')
                print()


lauspree = Gis_raster('data_source/lauspree_complete.csv', 'Lusatia-Spreewald', 'lauspree', 'gis_source/lauspree/', 'gis_export/lauspree/', 'epsg:25833')
ingo = Gis_raster('data_source/ingo_complete.csv', 'Ingolstadt', 'ingo', 'gis_source/ingo/', 'gis_export/ingo/', 'epsg:25832')

# lauspree.raster_mean_cluster('cluster')

# ingo.raster_mean_cluster('landscapes', 'ward')

# ingo.raster_mean_subset('field')

# ingo.raster_mean_subset('category')

# lauspree.raster_mean('landscapes')

lauspree.raster_mean('id')

# lauspree.gis_means('id')

