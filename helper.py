import os
import sys
from typing import Dict, Any, List, Optional, Tuple, Union

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
import matplotlib.colors as mcolors
import numpy as np
import geopandas as gpd
import rasterio as rio
from rasterio import features, transform
from rasterio.plot import show


class Helper:
    def __init__(
        self,
        outpaths: Optional[Dict[str, str]] = None,
    ):
        self.outpaths = outpaths if outpaths is not None else {}

    def convert_string_to_list(self, input_string) -> Union[List[str], None]:
        if input_string is None:
            return None
        elif isinstance(input_string, str):
            return [input_string]
        elif isinstance(input_string, list):
            return input_string
        else:
            raise ValueError("Input is neither a string or list of strings.")

    def check_existing_directory(
        self,
        filepath: str,
    ) -> None:
        directory = os.path.dirname(filepath)
        if not os.path.exists(directory):
            os.makedirs(directory)

    def overwrite_check(
        self,
        filepath: str,
        silent: bool,
        overwrite: bool,
        overwrite_all: bool,
    ) -> bool:
        if not overwrite and not overwrite_all and os.path.isfile(filepath):
            if silent:
                print(f"Loading existing file {filepath.split('/')[-1]}...")
                return False
            print(f"File {filepath.split('/')[-1]} already exists")
            try:
                # Attempt to get valid user input
                user_input = input(
                    f"Do you want to overwrite the existing file {filepath.split('/')[-1]}? [y/n]"
                ).lower()
                # If user presses ESC or doesn't provide input, it will be an empty string
                if user_input == "":
                    print("\nOperation aborted by user.")
                    sys.exit()  # Exits the program
                if user_input == "n":
                    print(f"Loading existing file {filepath.split('/')[-1]}...")
                    return False
                elif user_input == "y":
                    print(f"Creating file {filepath.split('/')[-1]}...")
                    return True
                else:
                    # If input is invalid
                    print("Invalid input. Please enter 'y' or 'n'.")
                    sys.exit()
            except KeyboardInterrupt:
                # Handle the case when the user presses ESC or interrupts input
                print("\nOperation aborted by user.")
                sys.exit()  # Exits the program
            except EOFError:
                # Handle the case of an empty input (in case ESC or similar key is pressed)
                print("\nOperation aborted by user.")
                sys.exit()  # Exits the program
        return True

    def check_substring_list(
        self,
        codes: List[str],  # A list of strings representing the codes to check
        paths: List[str],  # A list of strings representing the paths to check against
        verbose: bool = True,  # A boolean flag to enable verbose output, default is True
    ) -> Tuple[
        bool, List[str]
    ]:  # The function returns a tuple containing a boolean and a list of strings. The boolean indicates if all codes are present exactly once, and the list contains any missing codes.

        # handle empty codes list
        if not codes:
            if verbose:
                print("List check: Warning: 'codes' list is empty. Nothing to check.")
            return True, []
        # handle empty paths list
        if not paths:
            if verbose:
                print(
                    "List check: Warning: 'paths' list is empty. All codes are considered missing. Creating needed files..."
                )
            return False, codes

        # Track occurrences of each code in paths
        occurrences = {code: [path for path in paths if code in path] for code in codes}

        # Find missing codes (no occurrences)
        missing_codes = [code for code, files in occurrences.items() if not files]

        # Find duplicate paths (codes with more than one occurrence)
        duplicate_paths = [files for files in occurrences.values() if len(files) > 1]

        # Exit early if duplicates exist
        if duplicate_paths:
            if verbose:
                print(
                    f"List check: Error: Duplicate paths detected: {duplicate_paths}.\nExiting."
                )
                sys.exit()

        # Check if there are missing codes
        if missing_codes:
            if verbose:
                print(
                    f"List check: Warning: Missing codes: {missing_codes}. Creating needed files..."
                )
            return False, missing_codes

        # If no duplicates and no missing codes, all are exactly once
        if verbose:
            print(
                f"List check: All elements of 'codes' are present exactly once in 'paths'. Continuing..."
            )
        return True, []

    def quick_plot(
        self,
        type: str,  # The type of plot, either "shape" or "raster"
        file: Any,  #  The file to be plotted, which can be a GeoDataFrame for shapes or a NumPy array for rasters
        title: str,  # The title of the plot
        cmap: Optional[str] = None,  # The colormap to be used for rasters
        color_shape: bool = False,  # Whether to color the shapes based on their status
        ax: Optional[Axes] = None,  # The matplotlib axes to plot on, optional
        texc: bool = False,  # Whether to plot the excluded area shape
    ) -> None:
        if type == "shape":
            fig, ax = plt.subplots(figsize=(12, 8)) if ax is None else (None, ax)
            if texc:
                texc_shape = gpd.read_file(f"{self.outpaths['lq']}EXC.shp")
                texc_shape.plot(ax=ax, color="grey", lw=0)
            if color_shape:
                color_map = {
                    "exc": "red",
                    "res": "orange",
                    "free": "green",
                }
                colors = file["status"].map(
                    color_map
                )  # Map the status to the color_map
                file.plot(color=colors, lw=0, ax=ax)
            else:
                file.plot(ax=ax, lw=0)
            ax.set_title(title)
            plt.show() if fig else None
        if type == "raster":
            plt.figure(figsize=(12, 8))
            plt.title(
                title
                + f"\nmin={np.nanmin(file).astype(float).round(2)}, max={np.nanmax(file).astype(float).round(2)}"
            )
            show(file, cmap=cmap)

    def create_raster(
        self,
        gdf: gpd.GeoDataFrame,  # The GeoDataFrame containing the shapes to be rasterized
        value_column: str,  # The column name to be used for raster values
        raster_fn: str,  # The filename of the raster to be created
        aoi: gpd.GeoSeries,  # The GeoSeries containing the area of interest
        res: int,  # The resolution of the raster
        crs: str,  # The CRS of the raster
        all_touched: bool = False,  # If True, all pixels touched by geometries will be burned in. If false, only pixels whose center is within the polygon or that are selected by Bresenham’s line algorithm will be burned in.
    ) -> np.ndarray:
        xmin, ymin, xmax, ymax = (
            aoi.total_bounds
        )  # get maximum outer bounds of region from aoi shapefile
        w = (xmax - xmin) // res
        h = (ymax - ymin) // res

        out_meta = {
            "driver": "GTiff",
            "dtype": "float32",
            "height": h,
            "width": w,
            "nodata": np.nan,
            "count": 1,
            "crs": crs,
            "transform": transform.from_bounds(xmin, ymin, xmax, ymax, w, h),
            "compress": "lzw",
        }

        with rio.open(raster_fn, "w+", **out_meta) as out:
            out_arr = out.read(1)
            shapes = (
                (geom, value) for geom, value in zip(gdf.geometry, gdf[value_column])
            )
            burned = features.rasterize(
                shapes=shapes,
                fill=0,
                out=out_arr,
                transform=out.transform,
                all_touched=all_touched,
            )
            out.write_band(1, burned)

        return out_arr

    def format_p(self, p):
        """Format p-value with significance stars.

        Args:
            p (float or str): p-value to format

        Returns:
            str: Formatted p-value with significance indicators
        """
        try:
            p_value = float(p)
            if p_value < 0.001:
                return "< .001 ***"
            elif p_value < 0.01:
                return f"{p_value:.3f} **".lstrip("0")
            elif p_value < 0.05:
                return f"{p_value:.3f} *".lstrip("0")
            elif p_value == 1:
                return int(p)
            else:
                return f"{p_value:.3f}".lstrip("0")
        except (ValueError, TypeError):
            return str(p)

    def colormap_agreement(
        self,
        style: str,
    ):
        colors = [
            (0.5, 0.0, 0.0),  # Dark red (101)
            (1.0, 0.4, 0.4),  # Light red (150)
            (0.9, 0.9, 0.9),  # Light gray (200)
            (0.247, 0.0, 0.49),  # Black (250 - center, darkest)
            (0.9, 0.9, 0.9),  # Light gray (300)
            (0.5, 1.0, 0.5),  # Light green (350)
            (0.0, 0.5, 0.0),  # Dark green (400)
        ]

        if style == "merged":
            colors = colors
            positions = [
                0.0,
                (150 - 100) / 300,
                (200 - 100) / 300,
                (250 - 100) / 300,
                (300 - 100) / 300,
                (350 - 100) / 300,
                1.0,
            ]
            cmap = mcolors.LinearSegmentedColormap.from_list(
                style, list(zip(positions, colors))
            )
            norm = mcolors.TwoSlopeNorm(vmin=100, vcenter=250, vmax=400)
        elif style == "exc":
            colors = colors[0:2]
            positions = [0.0, 1.0]
            cmap = mcolors.LinearSegmentedColormap.from_list(
                style, list(zip(positions, colors))
            )
            norm = mcolors.Normalize(vmin=0, vmax=100)
        elif style == "res":
            colors = colors[2:5]
            positions = [0.0, 0.5, 1.0]
            cmap = mcolors.LinearSegmentedColormap.from_list(
                style, list(zip(positions, colors))
            )
            norm = mcolors.TwoSlopeNorm(vmin=0, vcenter=50, vmax=100)
        elif style == "free":
            colors = colors[5:7]
            print(colors)
            positions = [0.0, 1.0]
            cmap = mcolors.LinearSegmentedColormap.from_list(
                style, list(zip(positions, colors))
            )
            norm = mcolors.Normalize(vmin=0, vmax=100)

        return cmap, norm
