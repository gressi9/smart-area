# -*- coding: utf-8 -*-
"""
Created on Fri Jun 28 10:52:24 2024

@author: gresshlu
"""
import seaborn as sns
from textwrap import wrap
import matplotlib.pyplot as plt
import pandas as pd
import time

sns.set(font_scale=1.5, style="white")

from class_maps import Maps

class Maps_subset_field(Maps):
    def __init__(self, field, field_name,
                 filepath, rasterpath,
                 shape_aoi, shape_aoi_county, shape_excl, shape_wind, shape_wea, shape_cities,
                 region, short, energy,
                 crs, crs_name,
                 slices=None
                 ):
        super().__init__(filepath, rasterpath,
                     shape_aoi, shape_aoi_county, shape_excl, shape_wind, shape_wea, shape_cities,
                     region, short, energy,
                     crs, crs_name,
                     slices=None
                     )
        self.field = field
        self.field_name = field_name
        
    
    def set_title(self, column='field'):
        self.load_data()
        self.subset_id(column)
        
        if self.short == 'lauspree':
            wrapper = 66
        if self.short == 'ingo':
            wrapper = 60
            
        # set a title for the plot
        n = self.n_subset[self.field]
        
        self.ax.set_title('\n'.join(wrap(f'Perspectives of {self.field_name} (n={n}) on the suitability of landscapes for {self.energy} energy in the {self.region} region', wrapper))
                          + f'\n(min={self.minval:0.2f}, max={self.maxval:0.2f})',
                          weight='bold', loc='center', 
                          size=self.fontsizes['title'], pad=30)
            
    def save_fig(self, save=None):
        if save:
            plt.savefig(f'plots/{self.short}_{self.field}_{self.energy}', dpi=self.dpi)
        
    def check_colorbar_properties(self, cbar):
        print(f"Colorbar properties:\n"
              f" - orientation: {self.cbar.orientation}\n"
              f" - linewidth: {self.cbar.outline.get_linewidth()}\n"
              f" - edgecolor: {self.cbar.outline.get_edgecolor()}")
            
            
# initialise class objects for lauspree
lauspree_csv = pd.read_csv('data_source/lauspree_complete.csv', sep=',', header=0, index_col=0)

field_dict_eng = {'Bürgerinitiative': "citizens' initiative",
                  'Wirtschaftsverband': 'trade association',
                  'Bürgermeister': 'mayors',
                  'Wasserwirtschaft': 'water management',
                  'Natur- und Artenschutz': 'nature and species conservation',
                  'Landwirtschaft': 'agriculture',
                  'Sportverein': 'sports club',
                  'Landschaftspflege': 'landscape conservation',
                  'Regionalmanagement': 'regionalmanagement',
                  'Umwelt- und Klimaschutz': 'environmental and climate protection',
                  'Windenergie': 'wind energy associations',
                  'Projektentwicklung': 'project development',
                  'Fraktionssprecher Energie': 'spokesman for energy of a parliamentary group',
                  'Denkmalschutz': 'monument protection',
                  'Tourismus': 'tourism',
                  'Agrargenossenschaft': 'agricultural co-operatives',
                  'Forstwirtschaft': 'forestry',
                  'Wirtschaftsförderung': 'economic promotion',
                  'Energieversorgung': 'energy suppliers',
                  'Regionalsprecher': 'regional spokesperson',
                  'Bauleitplanung': 'land use planning',
                  'Energiegenossenschaft': 'energy co-operatives',
                  'Energiewirtschaft': 'energy industry',
                  'Solarenergie': 'solar energy associations'}

lauspree_csv['attribute_3'] = lauspree_csv['attribute_3'].replace(field_dict_eng)

lauspree_field_names = lauspree_csv['attribute_3'].unique().tolist()

lauspree_csv = pd.read_csv('data_source/lauspree_complete.csv', sep=',', header=0, index_col=0)

field_dict = {'Bürgerinitiative': 'bi',
              'Wirtschaftsverband': 'wivb',
              'Bürgermeister': 'bm',
              'Wasserwirtschaft': 'wawi',
              'Natur- und Artenschutz': 'nasch',
              'Landwirtschaft': 'lawi',
              'Sportverein': 'sport',
              'Landschaftspflege': 'lapf',
              'Regionalmanagement': 'regiom',
              'Umwelt- und Klimaschutz': 'uksch',
              'Windenergie': 'wind',
              'Projektentwicklung': 'projent',
              'Fraktionssprecher Energie': 'frak_energie',
              'Denkmalschutz': 'denksch',
              'Tourismus': 'tourism',
              'Agrargenossenschaft': 'agrargen',
              'Forstwirtschaft': 'fowi',
              'Wirtschaftsförderung': 'wifö',
              'Energieversorgung': 'enver',
              'Regionalsprecher': 'regsprech',
              'Bauleitplanung': 'baulp',
              'Energiegenossenschaft': 'energen',
              'Energiewirtschaft': 'enerwi',
              'Solarenergie': 'solar'}

lauspree_csv['attribute_3'] = lauspree_csv['attribute_3'].replace(field_dict)

lauspree_field_list = lauspree_csv['attribute_3'].unique().tolist()

lauspree_field_objects = []
for energy in ['Wind', 'PV']:
    for (field, field_name) in zip(lauspree_field_list, lauspree_field_names):
            lauspree_dict_field_data = {}
            lauspree_dict_field_data['field'] = field
            lauspree_dict_field_data['field_name'] = field_name
            lauspree_dict_field_data['filepath'] = 'data_source/lauspree_complete.csv'
            lauspree_dict_field_data['rasterpath'] = f'gis_export/lauspree/raster_subset/lauspree_{field}_{energy}_mean.tif'
            lauspree_dict_field_data['shape_aoi'] = 'gis_source/lauspree/aoi.shp'
            lauspree_dict_field_data['shape_aoi_county'] = 'gis_source/lauspree/aoi_county.shp'
            lauspree_dict_field_data['shape_excl'] = 'gis_source/lauspree/excl.shp'
            lauspree_dict_field_data['shape_wind'] = 'gis_source/lauspree/wind_suitability_zone.shp'
            lauspree_dict_field_data['shape_wea'] = 'gis_source/lauspree/wea.shp'
            lauspree_dict_field_data['shape_cities'] = 'gis_source/lauspree/cities.shp'
            lauspree_dict_field_data['region'] = 'Lusatia-Spreewald'
            lauspree_dict_field_data['short'] = 'lauspree'
            if energy == 'Wind':
                lauspree_dict_field_data['energy'] = 'wind'
            if energy == 'PV':
                lauspree_dict_field_data['energy'] = 'photovoltaic'
            lauspree_dict_field_data['crs'] = 'epsg:25833'
            lauspree_dict_field_data['crs_name'] = 'ETRS 1989 UTM Zone 33N'
            lauspree_field_objects.append(lauspree_dict_field_data)

for data in lauspree_field_objects:
    variable_name = f"lauspree_{data['field']}_{data['energy']}"
    exec(f"{variable_name} = Maps_subset_field(data['field'], data['field_name'], data['filepath'], data['rasterpath'], data['shape_aoi'], data['shape_aoi_county'], data['shape_excl'], data['shape_wind'], data['shape_wea'], data['shape_cities'], data['region'], data['short'], data['energy'], data['crs'], data['crs_name'])")
    

    
# initialise class objects for ingo
ingo_csv = pd.read_csv('data_source/ingo_complete.csv', sep=',', header=0, index_col=0)

ingo_csv['attribute_3'] = ingo_csv['attribute_3'].replace(field_dict_eng)

ingo_field_names = ingo_csv['attribute_3'].unique().tolist()

ingo_csv = pd.read_csv('data_source/ingo_complete.csv', sep=',', header=0, index_col=0)

ingo_csv['attribute_3'] = ingo_csv['attribute_3'].replace(field_dict)

ingo_field_list = ingo_csv['attribute_3'].unique().tolist()

ingo_field_objects = []
for energy in ['Wind', 'PV']:
    for (field, field_name) in zip(ingo_field_list, ingo_field_names):
            ingo_dict_field_data = {}
            ingo_dict_field_data['field'] = field
            ingo_dict_field_data['field_name'] = field_name
            ingo_dict_field_data['filepath'] = 'data_source/ingo_complete.csv'
            ingo_dict_field_data['rasterpath'] = f'gis_export/ingo/raster_subset/ingo_{field}_{energy}_mean.tif'
            ingo_dict_field_data['shape_aoi'] = 'gis_source/ingo/aoi.shp'
            ingo_dict_field_data['shape_aoi_county'] = 'gis_source/ingo/aoi_county.shp'
            ingo_dict_field_data['shape_excl'] = 'gis_source/ingo/excl.shp'
            ingo_dict_field_data['shape_wind'] = 'gis_source/ingo/wind_suitability_zone.shp'
            ingo_dict_field_data['shape_wea'] = 'gis_source/ingo/wea.shp'
            ingo_dict_field_data['shape_cities'] = 'gis_source/ingo/cities.shp'
            ingo_dict_field_data['region'] = 'Ingolstadt'
            ingo_dict_field_data['short'] = 'ingo'
            if energy == 'Wind':
                ingo_dict_field_data['energy'] = 'wind'
            if energy == 'PV':
                ingo_dict_field_data['energy'] = 'photovoltaic'
            ingo_dict_field_data['crs'] = 'epsg:25832'
            ingo_dict_field_data['crs_name'] = 'ETRS 1989 UTM Zone 32N'
            ingo_field_objects.append(ingo_dict_field_data)

for data in ingo_field_objects:
    variable_name = f"ingo_{data['field']}_{data['energy']}"
    exec(f"{variable_name} = Maps_subset_field(data['field'], data['field_name'], data['filepath'], data['rasterpath'], data['shape_aoi'], data['shape_aoi_county'], data['shape_excl'], data['shape_wind'], data['shape_wea'], data['shape_cities'], data['region'], data['short'], data['energy'], data['crs'], data['crs_name'])")


energy_list = ['wind', 'photovoltaic']

start_ingo = time.perf_counter()
for energy in energy_list:
    for field in ingo_field_list:
        command = f'ingo_{field}_{energy}.plot(save=True)'
        exec(command)
end_ingo = time.perf_counter()
print(f'+++ all maps for ingo field completed in {end_ingo - start_ingo:0.2f} seconds +++')
        
start_lauspree = time.perf_counter()
for energy in energy_list:
    for field in lauspree_field_list:
        command = f'lauspree_{field}_{energy}.plot(save=True)'
        exec(command)
end_lauspree = time.perf_counter()
print(f'+++ all maps for lauspree field completed in {end_lauspree - start_lauspree:0.2f} seconds +++')





        