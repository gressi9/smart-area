# -*- coding: utf-8 -*-
"""
Created on Tue Jul 30 10:23:22 2024

@author: gresshlu
"""

import pandas as pd

df = pd.read_excel('X:\SmartArea\Tabellen\LQ_lauspree.xlsx', header=0)

print(df)

# columns on which to apply the forward fill method
columns_to_fill = ['Landschaftsqualitäten', 'LQ', 'LQ_TEXT', 'Landschaftsleistung', 'LS', 'LS_TEXT']
# create df with filled columns
df_fill = df[columns_to_fill].ffill()

# assign filled columns back to original df
df[columns_to_fill] = df_fill

# create multiindex for the filled columns
df_multiindex = df.set_index(columns_to_fill)

print(df_multiindex)
print(df_multiindex.index.get_level_values('LQ').unique())
print(df_multiindex.wind_exc)

# select the area codes based on the exc/res/free columns for wind/pv
wind_exc_lauspree = df_multiindex.loc[df_multiindex['wind_exc'].notnull(), 'AREA_CODE'].tolist()
wind_res_lauspree = df_multiindex.loc[df_multiindex['wind_res'].notnull(), 'AREA_CODE'].tolist()
wind_free_lauspree = df_multiindex.loc[df_multiindex['wind_free'].notnull(), 'AREA_CODE'].tolist()

print(wind_exc_lauspree)
print(wind_res_lauspree)
print(wind_free_lauspree)