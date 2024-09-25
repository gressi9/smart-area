# -*- coding: utf-8 -*-
"""
Created on Thu May 16 15:08:04 2024

@author: gresshlu
"""

    if energy not in id_second_level:
        id_second_level[energy] = []
            
    id_second_level[energy].append(out_name)
    print(id_second_level)
    
for energy, paths_list in id_second_level.items():
for path in paths_list:
    with rasterio.open(path) as src:
        raster = src.read(1)
    raster_list.append(raster)
out_mean = np.nanmean(raster_list, axis=0)
    
with rasterio.open(id_second_level[energy][0]) as src:
    meta = src.meta.copy()
                            
# Write output file
out_name = f'{self.gis_export}{self.short}_ID_{energy}_mean.tif'
with rasterio.open(out_name, 'w+', **meta) as dst:
    dst.write(out_mean.astype(rasterio.float32), 1)
    
# outline entfernen bei violin plots
                # for collection in ax.collections:
                #     if isinstance(collection, matplotlib.collections.PolyCollection):
                #         collection.set_edgecolor(collection.get_facecolor())
                #         collection.set_facecolor('none')
                # for h in ax.legend_.legendHandles:
                #     if isinstance(h, matplotlib.patches.Rectangle):
                #         h.set_edgecolor(h.get_facecolor())
                #         h.set_facecolor('none')

        if cb_orientation == 'vertical':
            
            cbax = inset_axes(self.ax,
                        width='2.5%',  
                        height='100%',
                        loc='right',
                        borderpad=borderpad)
            
            self.cbar = self.fig.colorbar(mpl.cm.ScalarMappable(norm=norm, cmap=self.cmap), cax=cbax,
                              orientation='vertical', label=label)
            
            
        def process_rasters(raster_paths, energy_list, group_name):
            raster_dict = {energy: [k for k in raster_paths if energy in k] for energy in energy_list}
            for energy, paths_list in raster_dict.items():
                rasters = [rasterio.open(path).read(1) for path in paths_list]
                out_mean = np.nanmean(rasters, axis=0)
                with rasterio.open(raster_dict[energy][0]) as src:
                    meta = src.meta.copy()
                out_fn = f'{self.gis_export}{self.short}_{group_name}_{energy}_mean.tif'
                with rasterio.open(out_fn, 'w+', **meta) as dst:
                    dst.write(out_mean.astype(rasterio.float32), 1)
                end_time_loop = time.perf_counter()
                print(f'file {out_fn} written to directory in {end_time_loop - start_time_loop:0.2f} seconds')
                print()
                
                if group_name == 'landscapes':    
                    out_fn = f'{self.gis_export}TEST_{self.short}_{group_name}_{energy}_mean.tif'
                elif group_name == 'id':
                    out_fn = f'{self.gis_export}raster_id/{self.short}_ID{i}_{energy}_mean.tif'                   


