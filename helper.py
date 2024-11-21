import os
import sys
from typing import Dict, Any

from matplotlib import pyplot as plt
import geopandas as gpd
from rasterio.plot import show
import numpy as np

class Helper():
    def __init__(self, filepaths: Dict[str, str]):
        self.filepaths = filepaths
            
    def query_yes_no1(self, question: str):
        valid = {"yes": True, "y": True, "Yes": True, "Y": True, "ye": True, "no": False, "n": False, "No": False, "N": False}
        prompt = " [y/n] "

        while True:
            print(question + prompt)
            choice = input().lower()
            if choice in valid:
                return valid[choice]
            else:
                print("Please respond with 'yes' or 'no' " "(or 'y' or 'n').\n")
    
    def check_existing_directory(self, filepath: str) -> None:
        directory = os.path.dirname(filepath)
        if not os.path.exists(directory):
            os.makedirs(directory)
    
    def overwrite_check(self, filepath: str, silent: bool, overwrite: bool, check_only: bool = False) -> bool:
         # If only checking the file existence, return the result and skip all other logic
        if check_only:
            return os.path.isfile(filepath)
         
        if not overwrite and os.path.isfile(filepath):
            if silent:
                print(f"Loading existing file {filepath.split('/')[-1]}...")
                return False
            print(f"File {filepath.split('/')[-1]} already exists")
            try:
                # Attempt to get valid user input
                user_input = input(f"Do you want to overwrite the existing file {filepath.split('/')[-1]}? [y/n]").lower()
                # If user presses ESC or doesn't provide input, it will be an empty string
                if user_input == "":
                    print("\nOperation aborted by user.")
                    sys.exit() # Exits the program
                if user_input == 'n':
                    print(f"Loading existing file {filepath.split('/')[-1]}...")
                    return False
                elif user_input == 'y':
                    return True
                else:
                    # If input is invalid
                    print("Invalid input. Please enter 'y' or 'n'.")
                    sys.exit()
            except KeyboardInterrupt:
                # Handle the case when the user presses ESC or interrupts input
                print("\nOperation aborted by user.")
                sys.exit() # Exits the program
            except EOFError:
                # Handle the case of an empty input (in case ESC or similar key is pressed)
                print("\nOperation aborted by user.")
                sys.exit()  # Exits the program
        return True
    
    def quick_plot(self, type: str, file: Any, title: str, cmap: str = None, color_shape: bool = False, ax=None, exc: bool = False):
        if type == 'shape':
            fig, ax = plt.subplots(figsize=(12, 8))if ax is None else (None, ax)
            if exc:
                exc_shape = gpd.read_file(self.filepaths['exc'])
                exc_shape.plot(ax=ax, color='grey', lw=0)
            if color_shape:
                color_map = {'excluded': 'red', 'restricted': 'orange', 'potentially free': 'green'}
                colors = file['status'].map(color_map)
                file.plot(color=colors, lw=0, ax=ax)
            else:
                file.plot(ax=ax, lw=0)
            ax.set_title(title)
            plt.show() if fig else None
        if type == 'raster':
            plt.figure(figsize=(12, 8))
            plt.title(title + f"\nmin={np.nanmin(file).astype(float).round(2)}, max={np.nanmax(file).astype(float).round(2)}")
            show(file, cmap=cmap)
            # print(f"min={np.nanmin(file).round(2)}, max={np.nanmax(file).round(2)}")
