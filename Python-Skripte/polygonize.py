# -*- coding: utf-8 -*-
"""
Created on Wed Jul  3 13:14:55 2024

@author: gresshlu
"""

import rasterio
from rasterio.features import shapes
from shapely.geometry import shape
import geopandas as gpd
import numpy as np
import time

from class_data import Data

class Polygonize(Data):
    
    def __init__(self, filepath, rasterpath, energy, region, short, gis_export, crs, slices=None):
        super().__init__(filepath, region, short, slices=None)
        self.rasterpath = rasterpath
        self.energy = energy
        self.gis_export = gis_export
        self.crs = crs
        
    def polygonize(self, save=True):
        start_time = time.perf_counter()
        with rasterio.Env():
            with rasterio.open(self.rasterpath) as src:
                image = src.read(1)
                
                # create mask to exclude NaN values in resulting shapefile
                mask = np.isnan(image)
                
                results = (
                    {'properties': {'raster_val': v}, 'geometry': s}
                    for i, (s, v)
                    in enumerate(
                        shapes(image, mask=~mask, transform=src.transform)))
        geoms = list(results)
    
        gpd_polygonized_raster = gpd.GeoDataFrame.from_features(geoms)
        
        # Set the CRS of the GeoDataFrame
        gpd_polygonized_raster.set_crs(self.crs, inplace=True)
        
        if save:
            # Save the GeoDataFrame to a shapefile with the CRS
            gpd_polygonized_raster.to_file(f'{self.gis_export}shape_final/{self.short}_{self.energy}.shp', driver='ESRI Shapefile', mode='w')
        
        end_time = time.perf_counter()
        print(f"+++ shapefile '{self.short}_{self.energy}.shp' written to directory in {end_time - start_time:0.2f} seconds +++")
        
lmw = Polygonize('data_source/lauspree_complete.csv', 'gis_export/lauspree/lauspree_landscapes_Wind_mean.tif', 'wind', 'Lusatia-Spreewald', 'lauspree', 'gis_export/lauspree/', 'epsg:25833')
lmp = Polygonize('data_source/lauspree_complete.csv', 'gis_export/lauspree/lauspree_landscapes_PV_mean.tif', 'pv', 'Lusatia-Spreewald', 'lauspree', 'gis_export/lauspree/', 'epsg:25833')

imw = Polygonize('data_source/ingo_complete.csv', 'gis_export/ingo/ingo_landscapes_Wind_mean.tif', 'wind', 'Ingolstadt', 'ingo', 'gis_export/ingo/', 'epsg:25832')
imp = Polygonize('data_source/ingo_complete.csv', 'gis_export/ingo/ingo_landscapes_PV_mean.tif', 'pv', 'Ingolstadt', 'ingo', 'gis_export/ingo/', 'epsg:25832')

lmw.polygonize()
lmp.polygonize()

imw.polygonize()
imp.polygonize()

