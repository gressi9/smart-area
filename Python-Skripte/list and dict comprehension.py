# -*- coding: utf-8 -*-
"""
Created on Wed May 15 13:38:00 2024

@author: gresshlu
"""

import glob

raster_list_landscapes = glob.glob('gis_export/lauspree/raster_landscape/*.tif')

energy_list = ['PV', 'Wind']

raster_dict_landscapes = {
    energy: [k for k in raster_list_landscapes if energy in k]
    for energy in energy_list}

# print(raster_dict_landscapes)
# print()

raster_list_id = glob.glob('gis_export/lauspree/raster_id/single_value_raster/*.tif')

id_list = ['41', '42']



raster_dict_id = {
    int(key): {
        energy: [k for k in raster_list_id if energy in k and key in k]
        for energy in energy_list
    } for key in id_list
}

# print(raster_dict_id)
# print()

raster_list_cluster = glob.glob('gis_export/lauspree/raster_id/*.tif')

# print(raster_list_cluster)

cluster_dict = {'0': ['41', '48', '49', '52', '53', '54', '56', '58', '60', '61', '62', '63', '65', '66', '69', '70', '71', '72', '73', '77', '81', '84', '89', '91', '93', '94', '98', '100', '104', '105', '112', '114', '115', '119'], '1': ['42', '43', '44', '45', '47', '51', '55', '57', '59', '64', '74', '75', '76', '78', '79', '80', '82', '83', '85', '87', '95', '97', '101', '103', '106', '108', '110', '111', '113', '117', '118', '120']}

raster_dict_cluster = {}

for i, id_list in cluster_dict.items():
    raster_dict_cluster[i] = {}
    for energy in energy_list:
        raster_dict_cluster[i][energy] = []
        for n in id_list:
            raster_dict_cluster[i][energy].extend([k for k in raster_list_cluster if energy in k and n in k])


print(raster_dict_cluster)
