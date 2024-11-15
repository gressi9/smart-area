import os
import sys
from typing import Dict

from matplotlib import pyplot as plt
import geopandas as gpd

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
    
    def overwrite_check(self, filepath: str, silent: bool, overwrite: bool) -> bool:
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
    
    def quick_plot_shape(self, shape, title: str, color_map: bool = False, ax=None, exc: bool = False):
        fig, ax = plt.subplots(figsize=(12, 8))if ax is None else (None, ax)
        if exc:
            exc_shape = gpd.read_file(self.filepaths['exc'])
            exc_shape.plot(ax=ax, color='grey', lw=0)
        if color_map:
            color_map = {'excluded': 'red', 'restricted': 'orange', 'potentially free': 'green'}
            colors = shape['status'].map(color_map)
            shape.plot(color=colors, lw=0, ax=ax)
        else:
            shape.plot(ax=ax, lw=0)
        ax.set_title(title)
        plt.show() if fig else None