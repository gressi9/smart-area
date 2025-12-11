# config/ingo.py

from .models import RegionConfig

ingo_config = RegionConfig(
    name="Ingolstadt",
    short="ingo",
    crs="EPSG:25832",
    crs_name="ETRS 1989 UTM Zone 32N",
    filepaths={
        "lq_table": "X:/SmartArea/Tabellen/LQ_ingo.xlsx",
        "shapes": "X:/SmartArea/Shapes/ingo/*.shp",
        "csv": "X:/SmartArea/Tabellen/ingo_complete.csv",
        "aoi": "X:/SmartArea/python/gis_source/ingo/aoi.shp",
        "aoi_county": "X:/SmartArea/python/gis_source/ingo/aoi_county.shp",
        "wea": "X:/SmartArea/python/gis_source/ingo/wea.shp",
        "cities": "X:/SmartArea/python/gis_source/ingo/cities.shp",
    },
    outpaths={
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
    },
)
