# -*- coding: utf-8 -*-
"""
Spyder Editor

This is a temporary script file.
"""
# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

# SETUP

# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

import glob
import os
import geopandas as gpd
import time

start_time = time.perf_counter()


# Layer-Pfath
path = 'C:/Users/Antonia/Documents/Dokumente/Arbeit/HiWi_SmartArea/Projekt/SmartArea/GIS_Toni/Shapefiles/Layer/'
# Output path for LS
ls_path = 'C:/Users/Antonia/Documents/Dokumente/Arbeit/HiWi_SmartArea/Projekt/SmartArea/GIS_Toni/Shapefiles/LS/'
# Output path for LQ
lq_path = 'C:/Users/Antonia/Documents/Dokumente/Arbeit/HiWi_SmartArea/Projekt/SmartArea/GIS_Toni/Shapefiles/LQ/'
# Output path for EXC
exc_path = 'C:/Users/Antonia/Documents/Dokumente/Arbeit/HiWi_SmartArea/Projekt/SmartArea/GIS_Toni/Shapefiles/EXC/'


# -----------------------------------------
# TABLE
# -----------------------------------------

# # Opens excel file and reads specific table from file called "LQ"
# xls = pd.ExcelFile("C:/Users/Antonia/Documents/Dokumente/Arbeit/HiWi_SmartArea/Projekt/SmartArea/GIS_Toni/Dokumentation/Flaechenkategorien_Landschaftsqualitaeten_RI_Final_test2.xlsx", )
# lq_table = pd.read_excel(xls, 'LQ')
# #lq_table.groupby[('LQ')]
# #print(lq_table)



# -----------------------------------------
# LISTS
# -----------------------------------------

# Gives names of every .shp file in folder and puts them into a list
shp_files_names = [os.path.basename(x) for x in glob.glob(path + '*.shp')]

# Empty list for opened shapefiles
shp_files = []

# List with LQ_Text
lq_names = ['ALQ', 'SELQ', 'ELQ']

# Empty list for merged LQ
lq_merged = []

# Empty lists for EXC (o_h means without the military height restriction)
exc  = []
exc_o_h = []
# ---

# Empty lists named after LQ
alq      =  []
selq     =  []
elq      =  []
    
lq_lists = [alq,selq,elq]

# Empty lists named after LS
rtl  = []
las  = []
agr  = [] 
wood = []
raw  = []
res  = []
tif  = []
his  = []
eco  = []
wat  = []
pro  = []

# Lists with empty lists named after LS
ls_name_alq  = [rtl, las]
ls_name_selq = [agr, wood, raw, res, tif, his]
ls_name_elq  = [eco, wat, pro]

ls_lists     = [ls_name_alq, ls_name_selq, ls_name_elq]


# ---

# Lists with LS dependend on LQ
ls_alq     = [11, 12]
ls_selq    = [21, 22, 23, 24, 25, 26]
ls_elq     = [31, 32, 33]
  
ls_numbers = [ls_alq, ls_selq, ls_elq]
    

# Lists with LS-Names
ls_names_alq  = ['RTL', 'LAS']
ls_names_selq = ['AGR', 'WOOD', 'RAW', 'RES', 'TIF', 'HIS']
ls_names_elq  = ['ECO', 'WAT', 'PRO']
  
ls_names      = [ls_names_alq, ls_names_selq, ls_names_elq]


# Empty lists for merged objects
alq_merged  = []
selq_merged = []
elq_merged  = []
  
ls_merged   = [alq_merged, selq_merged, elq_merged]

# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

# FUNCTIONS

# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def ShapefilesToList():
    # Opens shapefiles and puts them in the right list according to LQ
    for x in shp_files_names:
        for l, n in zip(lq_names, lq_lists):
            if x.startswith(str(l)) == True:
                n.append(x)
        if '_9' in x and not '_9110' in x:
            exc_o_h.append(x)
        if '_9' in x:
            exc.append(x)
    for x in lq_lists:
        for y in x:
            for n, m in zip(ls_lists, ls_numbers):
                for l, o in zip(n, m):
                    name = '_'+str(o)
                    if name in y:
                        l.append(y)

def merge(input_list, name, input_path, output_path):
    shapefile_list = []
    for l in input_list:
        shp = gpd.read_file(input_path+l).to_crs('EPSG:25832')       
        shapefile_list.append(shp)
    file = gpd.pd.concat(shapefile_list)
    file.to_file(output_path+'/'+name+'.shp')
    return file
    
def createLS():
    print('Start of LS-Shapefiles')
    
    # Creates Shapefiles for every LS and puts the names of the shapefiles into the according lists
    for x, y, z in zip(ls_lists, ls_names, ls_merged):
        for l, n in zip(x, y):
            merge(l, n, path, ls_path)
            name = n+'.shp'
            z.append(name)
            print(n+' is done!') 
            
    print('--------------')
    
def createLQ():
    print('Start of LQ-Shapefiles')
    # Creates Shapefiles for every LQ from the lists with merged LS and puts the names of the shapefiles into the according list
    for l, n in zip(ls_merged, lq_names):
        merge(l, n, ls_path, lq_path)
        name = n+'.shp'
        lq_merged.append(name)
        print(n+' is done!')
        
    # Creates Shapefiles of EXC
    merge(exc, 'EXC', path, exc_path)
    merge(exc_o_h, 'EXC_o_H', path, exc_path)
    print('EXC is done!')

    print('--------------')
    
def createFinalSHP():
    print('Start of final Shapefile "LQ"')
    # Creates final Shapefile out of the merged LS Shapefiles (without EXC)
    merge(lq_merged, 'LQ', lq_path, path)
    print('LQ is done!')

def createAll():
    ShapefilesToList()
    createLS()
    createLQ()
    createFinalSHP()
    print('End of Script')
    print('________________________________________________________________________')

# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

# CODE

# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

createAll()

end_time = time.perf_counter()
print(f'Plot completed in: {end_time - start_time:0.2f}')


