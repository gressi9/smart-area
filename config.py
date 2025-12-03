# config.py

from typing import Dict, List

energy: List[str] = ["wind", "pv"]

scenarios: List[str] = ["nature"]

# Ingolstadt

filepaths_ingo: Dict[str, str] = {
    "lq_table": "X:/SmartArea/Tabellen/LQ_ingo.xlsx",
    "shapes": "X:/SmartArea/Shapes/ingo/*.shp",
    "csv": "X:/SmartArea/Tabellen/ingo_complete.csv",
    "aoi": "X:/SmartArea/python/gis_source/ingo/aoi.shp",
    "aoi_county": "X:/SmartArea/python/gis_source/ingo/aoi_county.shp",
    "wind_zones": "",  # no designated wind areas in Ingolstadt
    "wea": "X:/SmartArea/python/gis_source/ingo/wea.shp",
    "cities": "X:/SmartArea/python/gis_source/ingo/cities.shp",
}

outpaths_ingo: Dict[str, str] = {
    "lq": "X:/SmartArea/python/gis_export/ingo/lq/shapes_lq/",
    "ls": "X:/SmartArea/python/gis_export/ingo/lq/shapes_ls/",
    "full": "X:/SmartArea/python/gis_export/ingo/lq/",
    "excel": "X:/SmartArea/python/data_export/excel/",
    "shape": "X:/SmartArea/python/gis_export/ingo/survey/shapes/",
    "raster": "X:/SmartArea/python/gis_export/ingo/survey/raster/",
    "plots": "X:/SmartArea/python/plots/ingo/",
    "charts": "X:/SmartArea/python/plots/charts/",
    "restriction": "X:/SmartArea/python/gis_export/ingo/restrictions/",
    "ac": "X:/SmartArea/Shapes/ingo/ac/",
}

# Lausitz-Spreewald

filepaths_lauspree: Dict[str, str] = {
    "lq_table": "X:/SmartArea/Tabellen/LQ_lauspree.xlsx",
    "shapes": "X:/SmartArea/Shapes/lauspree/*.shp",
    "csv": "X:/SmartArea/Tabellen/lauspree_complete.csv",
    "aoi": "X:/SmartArea/python/gis_source/lauspree/aoi.shp",
    "aoi_county": "X:/SmartArea/python/gis_source/lauspree/aoi_county.shp",
    "wind_zones": "X:/SmartArea/python/gis_source/lauspree/wind_suitability_zone.shp",
    "wea": "X:/SmartArea/python/gis_source/lauspree/wea.shp",
    "cities": "X:/SmartArea/python/gis_source/lauspree/cities.shp",
}

outpaths_lauspree: Dict[str, str] = {
    "lq": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_lq/",
    "ls": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_ls/",
    "full": "X:/SmartArea/python/gis_export/lauspree/lq/",
    "excel": "X:/SmartArea/python/data_export/excel/",
    "shape": "X:/SmartArea/python/gis_export/lauspree/survey/shapes/",
    "raster": "X:/SmartArea/python/gis_export/lauspree/survey/raster/",
    "plots": "X:/SmartArea/python/plots/lauspree/",
    "charts": "X:/SmartArea/python/plots/charts/",
    "restriction": "X:/SmartArea/python/gis_export/lauspree/restrictions/",
}
