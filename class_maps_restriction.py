import seaborn as sns
import numpy as np
import rasterio as rio
from rasterio.plot import plotting_extent
import matplotlib.pyplot as plt
import time
import os
from typing import Dict, Union, Tuple, List

sns.set(font_scale=1.5, style="white")

from class_maps import Maps

class Maps_restriction(Maps):
    label_set = 'map_field'
    
    def __init__(self, filepaths: Dict[str, str], region: str, short: str, crs: str, crs_name: str, outpaths: Dict[str, str], slices=None):
        super().__init__(filepaths, region, short, crs, crs_name, outpaths, slices=None)
    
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
    'raster': 'X:/SmartArea/python/gis_export/lauspree/survey/raster/',
    'plots': 'X:/SmartArea/python/plots/lauspree/'
    }
lauspree = Maps_restriction(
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
    'raster': 'X:/SmartArea/python/gis_export/ingo/survey/raster/',
    'plots': 'X:/SmartArea/python/plots/ingo/'
    }
ingo = Maps_restriction(
    filepaths = filepaths_ingo,
    region = 'Ingolstadt',
    short = 'ingo',
    crs = 'epsg:25832',
    crs_name = 'ETRS 1989 UTM Zone 32N',
    outpaths = outpaths_ingo
    )