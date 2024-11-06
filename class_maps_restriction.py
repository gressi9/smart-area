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

class Maps_restriction(Maps):
    label_set = 'map_field'
    
    def __init__(self, filepaths: Dict[str, str], region: str, short: str, crs: str, crs_name: str, outpaths: Dict[str, str], slices=None):
        super().__init__(filepaths, region, short, crs, crs_name, outpaths, slices=None)
        
    def get_area_codes(self, printer: bool = False) -> Dict[str, Dict[str, List[int]]]:
        area_code_columns = [x for x in self.lq_df.columns if x.startswith(tuple(self.energy))]
                
        area_codes = {
            e: {
                col: self.lq_df[self.lq_df[col].notnull()]['AREA_CODE'].unique().tolist() 
                for col in area_code_columns 
                if e in col
                } 
            for e in self.energy
        }
        
        if printer:
            print(f"Area codes for region {self.region}:\n\n{area_codes}\n")
        
        return area_codes