# -*- coding: utf-8 -*-
"""
Created on Tue May 14 15:28:33 2024

@author: gresshlu
"""

import rasterio as rio
from rasterio.plot import show_hist
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib as mpl
import seaborn as sns
import numpy as np
import time
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
from matplotlib_scalebar.scalebar import ScaleBar
from textwrap import wrap
import matplotlib.image as img
import scienceplots
import matplotlib.patheffects as path_effects
import matplotlib.lines as mlines

sns.set(font_scale=1.5, style="white")

# plt.style.use('science')

from class_cluster import Cluster

class Maps(Cluster):
    """class for plotting maps from raster files"""
    
    # class variables
    
    fp_north_arrow = 'gis_source/north_arrow.png'
    
    fp_shape_ger = 'gis_source/ger.shp'
    
    cmap = 'RdYlGn'
    
    fontsizes = {'title': 20,
                 'legend': 16,
                 'colorbar_ticks': 16,
                 'colorbar_label': 16,
                 'scalebar': 16,
                 'crs_annotate': 6,
                 'city_labels': 14}
    
    dpi = 1200
          
    def __init__(self, filepath, rasterpath,
                 shape_aoi, shape_aoi_county, shape_excl, shape_wind, shape_wea, shape_cities,
                 region, short, energy,
                 crs, crs_name,
                 slices=None):
        super().__init__(filepath, region, short, slices=None)
        self.rasterpath = rasterpath
        self.shape_aoi = shape_aoi
        self.shape_aoi_county = shape_aoi_county
        self.shape_excl = shape_excl
        self.shape_wind = shape_wind
        self.shape_wea = shape_wea
        self.shape_cities = shape_cities
        self.energy = energy
        self.crs = crs
        self.crs_name = crs_name
        self.raster = None
        self.bounds = None
        self.maxval = None
        self.minval = None
        self.fig = None
        self.ax = None
        self.handles = []
        self.cbax = None
        self.cbar = None
            
    def read_raster(self):
        
        self.load_data()
        
        with rio.open(self.rasterpath) as src:
            self.raster = src.read(1)
        self.bounds = rio.plot.plotting_extent(src)
        self.maxval = round(np.nanmax(self.raster), 2)
        self.minval = round(np.nanmin(self.raster), 2)
        return self.raster, self.bounds, self.maxval, self.minval
    
    def subplot(self):
        self.fig, self.ax = plt.subplots(figsize=(10,10))
        return self.fig, self.ax
     
    def plot_aoi(self):
        aoi = gpd.read_file(self.shape_aoi)
        color = 'black'
        lw = 1.5
        aoi.plot(color='none', lw=lw, edgecolor=color, ax=self.ax, zorder=5)
        handle = mpl.patches.Patch(color=color, lw=lw, fill=False, 
                                   label=f'{self.region} region')
        self.handles.append(handle)
        
    def plot_aoi_county(self):
        aoi = gpd.read_file(self.shape_aoi_county)
        color = 'black'
        lw = 1.5
        aoi.plot(color='none', lw=lw, edgecolor=color, ax=self.ax, zorder=5)
        handle = mpl.patches.Patch(color=color, lw=lw, fill=False, 
                                   label=f'County boundaries\nof {self.region} region')
        self.handles.append(handle)
  
    def plot_excl(self):
        excl = gpd.read_file(self.shape_excl)
        color = 'grey'
        lw = 0
        alpha = 1
        excl.plot(color=color, lw=lw, alpha=alpha, ax=self.ax, zorder=4)
        handle = mpl.patches.Patch(color=color, lw=lw, fill=True, alpha=alpha, 
                                   label='Excluded areas')
        self.handles.append(handle)
        
    def plot_wind(self):
        wind = gpd.read_file(self.shape_wind)
        color = '#1B58E9'
        lw = 1.25
        hatch = '///'
        alpha = 1
        wind.plot(color='none', hatch=hatch, lw=lw, edgecolor=color, alpha=alpha, ax=self.ax, zorder=6)
        handle = mpl.patches.Patch(color=color, hatch=hatch, lw=lw, fill=False, alpha=alpha, 
                                   label='Wind energy suitability zones')
        self.handles.append(handle)
        
    def plot_wea(self):
        wea = gpd.read_file(self.shape_wea)
        wea = wea.to_crs(self.crs)
        color = 'red'
        ms = 0.95
        m = 'o'
        alpha = .75
        lw = 1.25
        
        wea.plot(color=color, ax=self.ax, marker=m, markersize=ms, alpha=alpha,
                 path_effects=[path_effects.Stroke(linewidth=lw, foreground='black'), path_effects.Normal()],
                 zorder=12)
        
        handle = mlines.Line2D([], [], color=color, marker=m, linestyle='None', markersize=10, label='Wind turbines')
        self.handles.append(handle)

    def plot_cities(self):
        cities = gpd.read_file(self.shape_cities)
        cities = cities.to_crs(self.crs)
        
        color = 'black'
        lw = 3
        ms = 10
        
        cities.plot(color=color, ax=self.ax, markersize=ms,
                    path_effects=[path_effects.Stroke(linewidth=lw, foreground='white'), path_effects.Normal()],
                    zorder=7)
        
        # get list of names and geometry for each point
        names = cities['name']
        geometries = cities['geometry']
        
        y_offset = 1000
        alpha = .8
        
        # plot labels for each point using their geometry
        for n, g in zip(names, geometries):
            xy=g.coords[0]
            self.ax.text(xy[0], (xy[1] + y_offset), n,
                         ha='center', va='bottom',
                         alpha=alpha,
                         fontsize=self.fontsizes['city_labels'],
                         path_effects=[path_effects.Stroke(linewidth=lw, foreground='white'), path_effects.Normal()],
                         zorder=10)
            
    def xy_labels_ticks(self):
        # remove y labels and ticks
        self.ax.set_ylabel('')
        self.ax.set_yticks([])
        self.ax.set_yticklabels([])
        
        # remove x labels and ticks
        self.ax.set_xlabel('')
        self.ax.set_xticks([])
        self.ax.set_xticklabels([])
        
    def north_arrow(self):
        # load a png image for the north arrow
        north_arrow_image = img.imread(self.fp_north_arrow)
        
        # create an inset axis based on the existing axis for placing the north arrow inside the plot
        if self.short == 'lauspree':
            ax_north = inset_axes(self.ax, width='5%', height='5%', loc='lower right',
                                  bbox_to_anchor=(-0.055, 0.06, 1, 1), bbox_transform=self.ax.transAxes)
        if self.short == 'ingo':
            ax_north = inset_axes(self.ax, width='5%', height='5%', loc='upper right',
                                  bbox_to_anchor=(-0.055, 0.015, 1, 1), bbox_transform=self.ax.transAxes)
        
        ax_north.imshow(north_arrow_image) # plot north arrow image on inset ax
        ax_north.axis('off') # turn off all axes and ticks etc. for north arrow
        
    def inset_map(self):
        # create an inset axis for placing an overwiew map inside the plot
        inset_map = inset_axes(self.ax, width='17.5%', height='17.5%', loc='upper left',
                               bbox_to_anchor=(-0.0225, 0.015, 1, 1), bbox_transform=self.ax.transAxes)
        
        ger_shp = gpd.read_file(self.fp_shape_ger)
        ger_shp.plot(color='none', linewidth=.5, edgecolor='k', ax=inset_map)
        
        aoi_shp = gpd.read_file(self.shape_aoi)
        aoi_shp = aoi_shp.to_crs(ger_shp.crs)
        aoi_shp.plot(facecolor='red', linewidth=0, ax=inset_map)
        
        inset_map.set_xticks([])
        inset_map.set_yticks([])
        
        # Set the linewidth and color of the inset frame
        for spine in inset_map.spines.values():
            spine.set_linewidth(1)  # Set the desired linewidth here
            spine.set_edgecolor('black') # Set the desired color here
        
    def colorbar(self):
        norm = mpl.colors.Normalize(vmin=0, vmax=100) # set colorbar range from 0 to 100
        label = 'average suitability score of landscape'
        borderpad = -3
        pad = 10
        
        cbax = inset_axes(self.ax,
                    width='100%',  
                    height='2.5%',
                    loc='lower center',
                    borderpad=borderpad)
        
        self.cbar = self.fig.colorbar(mpl.cm.ScalarMappable(norm=norm, cmap=self.cmap), cax=cbax,
                    orientation='horizontal', label=label)
        
        # Manually set the tick positions
        self.cbar.set_ticks([0, 20, 40, 60, 80, 100])
                       
        cbax.tick_params(which='major', labelsize=self.fontsizes['colorbar_ticks'], length=7, width=1)
        cbax.tick_params(which='minor', labelsize=self.fontsizes['colorbar_ticks'], length=4, width=1)
        
        self.cbar.set_label(label, fontsize=self.fontsizes['colorbar_label'], labelpad=pad)
        
        # Set the linewidth and color of the colorbar frame
        for spine in cbax.spines.values():
            spine.set_linewidth(1)  # Set the desired linewidth here
            spine.set_edgecolor('black')  # Set the desired edge color here

    def scalebar(self):
        # Create a FontProperties object with the desired fontsize
        font_properties = {'size': self.fontsizes['scalebar']}        
        
        # add a scalebar
        scalebar = ScaleBar(dx=1, location='lower right', 
                                    box_alpha=1, scale_loc='top',
                                    font_properties=font_properties)
        self.ax.add_artist(scalebar)
        
    def crs_annotate(self):
        alpha=.8
        self.ax.text(0.0225, 0,
                     f'{self.crs_name}',
                     alpha=alpha,
                     fontsize=self.fontsizes['crs_annotate'],
                     transform=self.ax.transAxes)
        
    def add_legend(self):
        # Add the legend to the plot for the shapefiles, handles create above in function
        if self.short == 'lauspree':
            self.ax.legend(handles=self.handles, loc='upper right', frameon=False, fontsize=self.fontsizes['legend'])
        if self.short == 'ingo':
            self.ax.legend(handles=self.handles, loc='lower left', frameon=False, fontsize=self.fontsizes['legend'])
        
    def plot_raster(self):
        # plot the raster file as an image                
        self.ax.imshow(self.raster, extent=self.bounds, # use the bounds as extent for image plot
                       cmap=self.cmap, vmin=0, vmax=100) # apply colormap and range to raster
        
    def set_title(self):        
        if self.short == 'lauspree':
            wrapper = 66
        if self.short == 'ingo':
            wrapper = 60
            
        # set a title for the plot
        self.ax.set_title('\n'.join(wrap(f'Stakeholder perspectives (n={self.n}) on the suitability of landscapes for energy in the {self.region} region', wrapper))
                          + f'\n(min={self.minval:0.2f}, max={self.maxval:0.2f})',
                          weight='bold', loc='center', 
                          size=self.fontsizes['title'], pad=30)
     
        
    def save_fig(self, save=None):
        if save:
            plt.savefig(f'plots/{self.short}_{self.energy}', dpi=self.dpi)
        
    def plot(self, save=None):
        start_time = time.perf_counter()

        self.read_raster()
        self.subplot()
        
        # plot raster as image
        self.plot_raster()
                
        # plot excluded areas and aoi shapefile
        self.plot_aoi()
        
        # plot county boundaries (Landkreisgrenzen) if necessary
        # self.plot_aoi_county()
        
        # plot the wind energy suitability zones for wind energy in Lusatia-Spreewald
        if self.energy == 'wind' and self.short == 'lauspree':
            self.plot_wind()
        
        # plot the excluded areas (built up areas, water bodies, relief)
        self.plot_excl()
        # plot capital cities of counties
        self.plot_cities()
        
        # if self.energy == 'wind':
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
        self.crs_annotate()
        # set title for plot
        self.set_title()
        # add legend
        self.add_legend()
                       
                        
        # remove spines from map layout                            
        self.ax.spines[:].set_visible(False)
                
        plt.tight_layout()
        
        self.save_fig(save)
        
        plt.show()
        
        end_time = time.perf_counter()
        print(f'plot completed in {end_time - start_time:0.2f} seconds')
    
    def hist_raster(self):
        self.read_raster()
        self.subplot()
        
        show_hist(self.raster, bins=50, lw=0.0, stacked=False, alpha=0.3, histtype='stepfilled', title='Histogram')
        
        plt.show()
        
    def plot_naked(self, save=None):
            self.read_raster()
            self.subplot()
            
            # plot raster as image
            self.plot_raster()
                    
            # plot excluded areas and aoi shapefile
            self.plot_aoi()
            
            # remove spines from map layout                            
            self.ax.spines[:].set_visible(False)
            
            # remove ticks and labels of map
            self.xy_labels_ticks()
            
            self.save_fig(save)

### LAUSPREE ###
lauspree_lmw = Maps('data_source/lauspree_complete.csv', 'gis_export/lauspree/lauspree_landscapes_Wind_mean.tif', 'gis_source/lauspree/aoi.shp', 'gis_source/lauspree/aoi_county.shp', 'gis_source/lauspree/excl.shp', 'gis_source/lauspree/wind_suitability_zone.shp', 'gis_source/lauspree/wea.shp', 'gis_source/lauspree/cities.shp',
                        'Lusatia-Spreewald', 'lauspree', 'wind', 'epsg:25833', 'ETRS 1989 UTM Zone 33N')

lauspree_lmp = Maps('data_source/lauspree_complete.csv', 'gis_export/lauspree/lauspree_landscapes_PV_mean.tif', 'gis_source/lauspree/aoi.shp', 'gis_source/lauspree/aoi_county.shp', 'gis_source/lauspree/excl.shp', 'gis_source/lauspree/wind_suitability_zone.shp', 'gis_source/lauspree/wea.shp', 'gis_source/lauspree/cities.shp',
                        'Lusatia-Spreewald', 'lauspree', 'photovoltaic', 'epsg:25833', 'ETRS 1989 UTM Zone 33N')

### INGO ###
ingo_lmw = Maps('data_source/ingo_complete.csv', 'gis_export/ingo/ingo_landscapes_Wind_mean.tif', 'gis_source/ingo/aoi.shp', 'gis_source/ingo/aoi_county.shp', 'gis_source/ingo/excl.shp', '', 'gis_source/ingo/wea.shp', 'gis_source/ingo/cities.shp',
               'Ingolstadt', 'ingo', 'wind', 'epsg:25832', 'ETRS 1989 UTM Zone 32N')

ingo_lmp = Maps('data_source/ingo_complete.csv', 'gis_export/ingo/ingo_landscapes_PV_mean.tif', 'gis_source/ingo/aoi.shp', 'gis_source/ingo/aoi_county.shp', 'gis_source/ingo/excl.shp', '', 'gis_source/ingo/wea.shp', 'gis_source/ingo/cities.shp',
               'Ingolstadt', 'ingo', 'photovoltaic', 'epsg:25832', 'ETRS 1989 UTM Zone 32N')

# lauspree_lmw.plot()
# lauspree_lmp.plot(save=True)

# ingo_lmp.plot(save=True)
# ingo_lmw.plot(save=True)
        