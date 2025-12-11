# config/lauspree.py

from typing import Dict

from .models import RegionConfig

lauspree_config = RegionConfig(
    name="Lausitz-Spreewald",
    short="lauspree",
    crs="EPSG:25833",
    crs_name="ETRS 1989 UTM Zone 33N",
    filepaths={
        "lq_table": "X:/SmartArea/Tabellen/LQ_lauspree.xlsx",
        "shapes": "X:/SmartArea/Shapes/lauspree/*.shp",
        "csv": "X:/SmartArea/Tabellen/lauspree_complete.csv",
        "aoi": "X:/SmartArea/python/gis_source/lauspree/aoi.shp",
        "aoi_county": "X:/SmartArea/python/gis_source/lauspree/aoi_county.shp",
        "wind_zones": "X:/SmartArea/python/gis_source/lauspree/wind_suitability_zone.shp",
        "wea": "X:/SmartArea/python/gis_source/lauspree/wea.shp",
        "cities": "X:/SmartArea/python/gis_source/lauspree/cities.shp",
    },
    outpaths={
        "lq": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_lq/",
        "ls": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_ls/",
        "full": "X:/SmartArea/python/gis_export/lauspree/lq/",
        "excel": "X:/SmartArea/python/data_export/excel/",
        "shape": "X:/SmartArea/python/gis_export/lauspree/survey/shapes/",
        "raster": "X:/SmartArea/python/gis_export/lauspree/survey/raster/",
        "plots": "X:/SmartArea/python/plots/lauspree/",
        "charts": "X:/SmartArea/python/plots/charts/",
        "restriction": "X:/SmartArea/python/gis_export/lauspree/restrictions/",
        "ac": "X:/SmartArea/Shapes/lauspree/ac/",
    },
)
