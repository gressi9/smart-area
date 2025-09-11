# -*- coding: utf-8 -*-
"""
Created on Fri Jun 28 10:52:24 2024

@author: gresshlu
"""
import string
import seaborn as sns
import numpy as np
import rasterio as rio
from rasterio.plot import plotting_extent
import matplotlib.pyplot as plt
import time
import os
from typing import Dict, Union, Tuple

sns.set(font_scale=1.5, style="white")

from class_maps import Maps

class Maps_subset_field(Maps):
    label_set = 'map_field'
    
    def __init__(self, filepaths: Dict[str, str], region: str, short: str, crs: str, crs_name: str, outpaths: Dict[str, str], slices=None):
        super().__init__(filepaths, region, short, crs, crs_name, outpaths, slices=None)
        
    def read_raster(self, field: str, energy: str) -> Union[np.ndarray, Tuple[float, float, float, float], float, float]:
        if energy not in self.energy:
            raise ValueError (f"Invalid value for energy: {energy}.\n\nExpected one of {self.energy}")
        df =  self.read_csv()
        field_list = df['field'].unique().tolist()
        if field not in field_list:
            raise ValueError (f"Invalid value for field: {field}.\n\nExpected one of {field_list}")
          
        with rio.open(f"{self.outpaths['raster']}raster_subset/field/{self.short}_{field}_{energy}_mean.tif") as src:
            self.raster = src.read(1)

        self.bounds = plotting_extent(src)
        self.maxval = np.nanmax(self.raster).astype(float)
        self.minval = np.nanmin(self.raster).astype(float)
        
        return self.raster, self.bounds, self.maxval, self.minval
    
    def set_title(self, field: str, energy: str) -> None:
        language = self.language
        if energy not in self.energy:
            raise ValueError (f"Invalid value for energy: {energy}.\n\nExpected one of {self.energy}")
        if energy == 'wind' and language == 'en':
            energy_name = 'wind energy'
        if energy == 'wind' and language == 'de':
            energy_name = 'Windenergie'
        if energy == 'pv' and language == 'en':
            energy_name = 'photovoltaic energy'
        if energy == 'pv' and language == 'de':
            energy_name = 'Freiflächenphotovoltaik'
        
        n_field = self.get_count('field')[field]
        
        if language == 'en':
            field_name = self.translations_field[field]
        else:
            field_name = field
        
        translation_vars = {
            'field_name': field_name,
            'n_field': n_field,
            'energy_name': energy_name,
            'region': self.region,
            'minval': self.minval,
            'maxval': self.maxval
        }
                
        # set a title for the plot
        self.ax.set_title(self.translate(self.label_set, 'title', **translation_vars),
                          weight='bold', loc='center', 
                          size=self.fontsizes_map['title'], pad=30)
        
    def save_fig(self, field: str, energy: str, save: bool = False):
        save_fn = f"{self.outpaths['plots']}maps_field/{self.short}_{field}_{energy}_{self.language}.png"
        directory = os.path.dirname(save_fn)
        if not os.path.exists(directory):
            os.makedirs(directory)
        if save:
            plt.savefig(save_fn, dpi=self.dpi)    
            
    def plot(self, field: str, energy: str, language: str = 'en', save: bool = False):
        self.handles = []  # Reset handles at the start of each plot (otherwise the legend handles pile up for consecutive plot calls)
        self.set_language(language)
        start_time = time.perf_counter()

        self.read_raster(field, energy)
        self.subplot()
        
        # plot raster as image
        self.plot_raster()
                
        # plot excluded areas and aoi shapefile
        self.plot_aoi()
        
        # plot county boundaries (Landkreisgrenzen) if necessary
        # self.plot_aoi_county()
        
        # plot the wind energy suitability zones for wind energy in Lausitz-Spreewald
        if energy == 'wind' and self.short == 'lauspree':
            self.plot_wind_zones()
        
        # plot the excluded areas (built up areas, water bodies, relief)
        self.plot_exc()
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
        # add colorbar
        self.colorbar()
        # add scalebar
        self.scalebar()
        # add crs annotation as text
        self.annotate_crs()
        # set title for plot
        self.set_title(field, energy)
        # add legend
        self.add_legend()
                       
        # remove spines from map layout                            
        self.ax.spines[:].set_visible(False)
                
        plt.tight_layout()
        
        self.save_fig(field, energy, save)
        
        plt.show()
        
        end_time = time.perf_counter()
        print(f"plot completed in {end_time - start_time:0.2f} seconds")
        
    def plot_energy_comparison(self, field: str, language: str = "en", save: bool = False):
        """Plots both wind and PV energy maps side by side using subplots."""
        self.set_language(language)
        start_time = time.perf_counter()

        fig, axes = plt.subplots(1, 2, figsize=(20, 10), constrained_layout=True)
        
        titles_letter = iter(string.ascii_uppercase)
        
        for ax, energy in zip(axes, ['wind', 'pv']):
            self.handles = []  # Reset handles at the start of each plot
            self.ax = ax  # Assign the current axis to self.ax for compatibility with existing methods
            self.fig = fig
            
            if energy == 'wind' and language == 'en':
                energy_name = 'Wind'
            if energy == 'wind' and language == 'de':
                energy_name = 'Windenergie'
            if energy == 'pv' and language == 'en':
                energy_name = 'PV'
            if energy == 'pv' and language == 'de':
                energy_name = 'Freiflächenphotovoltaik'
            
        
            self.read_raster(field, energy)
            
            # Plot raster as an image
            self.plot_raster()
            self.plot_aoi()
            self.plot_exc()
            self.plot_cities()
            
            # Additional plots or overlays specific to wind energy
            if energy == 'wind' and self.short == 'lauspree':
                self.plot_wind_zones()
            
            if language == "en":
                figure = "Figure"
                group = f"Group '{field}'"
            if language == "de":
                figure = "Abbildung"
                group = f"Gruppe '{field}'"
                
            # Remove ticks and labels of map
            self.xy_labels_ticks()
            # Add title for each subplot
            self.ax.set_title(rf"$\mathbf{{{next(titles_letter)}\ }}$" + f"{self.region} - {energy_name}\n{group}", loc="left", size=self.fontsizes_map["title"], pad=25)
            
            self.north_arrow()
            self.inset_map()
            self.colorbar()
            self.scalebar()
            self.annotate_crs()
            self.add_legend()
            self.ax.spines[:].set_visible(False)
            
            number_ingo = "3"
            number_lauspree = "4"
            
            if self.short == "ingo":
                self.fig.suptitle(f"{figure} {number_ingo}", x=0.05, y=1.069, ha="left", fontsize=self.fontsizes_map["suptitle"], weight="bold")
            if self.short == "lauspree":
                self.fig.suptitle(f"{figure} {number_lauspree}", x=0.00, y=1.069, ha="left", fontsize=self.fontsizes_map["suptitle"], weight="bold")
 
        # plt.tight_layout()
        
        if save:
            save_fn = f"{self.outpaths['plots']}/maps_field/comparison_{self.short}_{field}_{self.language}.png"
            self.check_existing_directory(save_fn)
            plt.savefig(save_fn, dpi=self.dpi, bbox_inches="tight")

        plt.show()
        
        end_time = time.perf_counter()
        print(f"Comparison plot completed in {end_time - start_time:0.2f} seconds")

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
lauspree = Maps_subset_field(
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
ingo = Maps_subset_field(
    filepaths = filepaths_ingo,
    region = 'Ingolstadt',
    short = 'ingo',
    crs = 'epsg:25832',
    crs_name = 'ETRS 1989 UTM Zone 32N',
    outpaths = outpaths_ingo
    )

lauspree.plot("Natur- und Artenschutz", "wind", language="de", save=True)
lauspree.plot("Natur- und Artenschutz", "pv", language="de", save=True)

ingo.plot("Natur- und Artenschutz", "wind", language="de", save=True)
ingo.plot("Natur- und Artenschutz", "pv", language="de", save=True)