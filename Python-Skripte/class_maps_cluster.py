# -*- coding: utf-8 -*-
"""
Created on Wed Jun 26 15:05:14 2024

@author: gresshlu
"""
import seaborn as sns
from textwrap import wrap
import matplotlib.pyplot as plt

from class_maps import Maps

sns.set(font_scale=1.5, style="white")

class Maps_cluster(Maps):
    
    def __init__(self, filepath, rasterpath,
                 shape_aoi, shape_aoi_county, shape_excl, shape_wind, shape_wea, shape_cities,
                 region, short, energy,
                 crs, crs_name,
                 cluster,
                 slices=None):
        super().__init__(filepath, rasterpath,
                     shape_aoi, shape_aoi_county, shape_excl, shape_wind, shape_wea, shape_cities,
                     region, short, energy,
                     crs, crs_name,
                     slices=None)
        self.cluster = cluster
        
        
    def set_title(self, slice_name='landscapes', linkage='ward'):
        self.load_data()
        self.slice_data(slice_name)
        self.cluster_data(slice_name)
        self.clustering(slice_name, linkage)
        
        index_count = self.df_sliced.groupby(level=1).size()
        
        n = index_count[int(self.cluster)-1]

        if self.short == 'lauspree':
            wrapper = 66
        if self.short == 'ingo':
            wrapper = 60
            
        # set a title for the plot
        self.ax.set_title('\n'.join(wrap(f'Stakeholder perspectives of cluster {self.cluster} (n={n}) on the suitability of landscapes for {self.energy} energy in the {self.region} region', wrapper))
                          + f'\n(min={self.minval:0.2f}, max={self.maxval:0.2f})',
                          weight='bold', loc='center', 
                          size=self.fontsizes['title'], pad=30)
    
    def save_fig(self, save=None):
        if save:
            plt.savefig(f'plots/{self.short}_cluster{self.cluster}_{self.energy}', dpi=self.dpi)
 
        
lauspree_mwc0 = Maps_cluster('data_source/lauspree_complete.csv', 'gis_export/lauspree/raster_cluster/lauspree_cluster0_Wind_mean.tif', 'gis_source/lauspree/aoi.shp', 'gis_source/lauspree/aoi_county.shp', 'gis_source/lauspree/excl.shp', 'gis_source/lauspree/wind_suitability_zone.shp', 'gis_source/lauspree/wea.shp', 'gis_source/lauspree/cities.shp',
                        'Lusatia-Spreewald', 'lauspree', 'wind', 'epsg:25833', 'ETRS 1989 UTM Zone 33N', '1')

lauspree_mwc1 = Maps_cluster('data_source/lauspree_complete.csv', 'gis_export/lauspree/raster_cluster/lauspree_cluster1_Wind_mean.tif', 'gis_source/lauspree/aoi.shp', 'gis_source/lauspree/aoi_county.shp', 'gis_source/lauspree/excl.shp', 'gis_source/lauspree/wind_suitability_zone.shp', 'gis_source/lauspree/wea.shp', 'gis_source/lauspree/cities.shp',
                        'Lusatia-Spreewald', 'lauspree', 'wind', 'epsg:25833', 'ETRS 1989 UTM Zone 33N', '2')

lauspree_pvc0 = Maps_cluster('data_source/lauspree_complete.csv', 'gis_export/lauspree/raster_cluster/lauspree_cluster0_PV_mean.tif', 'gis_source/lauspree/aoi.shp', 'gis_source/lauspree/aoi_county.shp', 'gis_source/lauspree/excl.shp', 'gis_source/lauspree/wind_suitability_zone.shp', 'gis_source/lauspree/wea.shp', 'gis_source/lauspree/cities.shp',
                        'Lusatia-Spreewald', 'lauspree', 'photovoltaic', 'epsg:25833', 'ETRS 1989 UTM Zone 33N', '1')

lauspree_pvc1 = Maps_cluster('data_source/lauspree_complete.csv', 'gis_export/lauspree/raster_cluster/lauspree_cluster1_PV_mean.tif', 'gis_source/lauspree/aoi.shp', 'gis_source/lauspree/aoi_county.shp', 'gis_source/lauspree/excl.shp', 'gis_source/lauspree/wind_suitability_zone.shp', 'gis_source/lauspree/wea.shp', 'gis_source/lauspree/cities.shp',
                        'Lusatia-Spreewald', 'lauspree', 'photovoltaic', 'epsg:25833', 'ETRS 1989 UTM Zone 33N', '2')

ingo_mwc0 = Maps_cluster('data_source/ingo_complete.csv', 'gis_export/ingo/raster_cluster/ingo_cluster0_Wind_mean.tif', 'gis_source/ingo/aoi.shp', 'gis_source/ingo/aoi_county.shp', 'gis_source/ingo/excl.shp', '', 'gis_source/ingo/wea.shp', 'gis_source/ingo/cities.shp',
               'Ingolstadt', 'ingo', 'wind', 'epsg:25832', 'ETRS 1989 UTM Zone 32N', '1')

ingo_mwc1 = Maps_cluster('data_source/ingo_complete.csv', 'gis_export/ingo/raster_cluster/ingo_cluster1_Wind_mean.tif', 'gis_source/ingo/aoi.shp', 'gis_source/ingo/aoi_county.shp', 'gis_source/ingo/excl.shp', '', 'gis_source/ingo/wea.shp', 'gis_source/ingo/cities.shp',
               'Ingolstadt', 'ingo', 'wind', 'epsg:25832', 'ETRS 1989 UTM Zone 32N', '2')

ingo_pvc0 = Maps_cluster('data_source/ingo_complete.csv', 'gis_export/ingo/raster_cluster/ingo_cluster0_PV_mean.tif', 'gis_source/ingo/aoi.shp', 'gis_source/ingo/aoi_county.shp', 'gis_source/ingo/excl.shp', '', 'gis_source/ingo/wea.shp', 'gis_source/ingo/cities.shp',
               'Ingolstadt', 'ingo', 'photovoltaic', 'epsg:25832', 'ETRS 1989 UTM Zone 32N', '1')

ingo_pvc1 = Maps_cluster('data_source/ingo_complete.csv', 'gis_export/ingo/raster_cluster/ingo_cluster1_PV_mean.tif', 'gis_source/ingo/aoi.shp', 'gis_source/ingo/aoi_county.shp', 'gis_source/ingo/excl.shp', '', 'gis_source/ingo/wea.shp', 'gis_source/ingo/cities.shp',
               'Ingolstadt', 'ingo', 'photovoltaic', 'epsg:25832', 'ETRS 1989 UTM Zone 32N', '2')




lauspree_mwc0.plot(save=True)

lauspree_pvc0.plot(save=True)

lauspree_mwc1.plot(save=True)

lauspree_pvc1.plot(save=True)

ingo_mwc0.plot(save=True)

ingo_pvc0.plot(save=True)

ingo_mwc1.plot(save=True)

ingo_pvc1.plot(save=True)
