# utils.py

import os
from pathlib import Path
import sys
import time
from typing import Any, List, Optional, Sequence, Union
from matplotlib import pyplot as plt
from matplotlib.axes import Axes
import geopandas as gpd
import numpy as np
import rasterio as rio
from rasterio import features, transform
from rasterio.plot import show
import keyboard


def print_save_message(
    save_fn: Path,
    start_time: float,
    save: bool,
) -> None:
    """Print a completion message with file creation time and save status.

    Generates and prints a formatted message indicating successful file creation,
    elapsed execution time, and whether the file was actually saved to disk. This
    utility function provides user feedback for file operations, particularly useful
    in batch processing workflows where multiple files are generated. The message
    includes the filename, execution time rounded to 2 decimal places, and an optional
    note if save=False indicating the file was not persisted to disk.

    Parameters
    ----------
    save_fn : Path
        Path object representing the file that was created. Only the filename component
        (save_fn.name) is included in the printed message, not the full path.
    start_time : float
        Timestamp from time.perf_counter() marking the start of the operation. Used to
        calculate elapsed time by subtracting from the current time.perf_counter() value.
    save : bool
        Whether the file was actually saved to disk. If False, appends "(not saved as
        save=False)" to the message to indicate the file was processed but not persisted.
        If True, only shows the creation message without additional notes.
    """
    filename = save_fn.name
    print(
        f"Done! Created file {filename} in {time.perf_counter() - start_time:0.2f} seconds"
        + ("" if save else " (not saved as save=False)")
    )


def check_existing_directory(filepath: str) -> None:
    """Ensure the directory for a file path exists, creating it if necessary.

    Extracts the directory path from the given filepath and creates the directory
    (including any missing parent directories) if it doesn't already exist. If
    directory creation fails, prints an error message and exits the program.

    Parameters
    ----------
    filepath : str
        Full file path (including filename) whose parent directory should be verified
        or created. The directory portion is extracted using os.path.dirname().

    Raises
    ------
    SystemExit
        If directory creation fails due to OSError (e.g., permission denied).
    """
    directory = os.path.dirname(filepath)
    if not os.path.exists(directory):
        try:
            os.makedirs(directory)
        except OSError as e:
            print(f"Error creating directory {directory}: {e}")
            sys.exit(1)


def convert_string_to_list(
    input_string: Optional[Union[str, List[str]]],
) -> List[str]:
    """Convert a string or list of strings to a list format.

    Parameters
    ----------
    input_string : Optional[Union[str, List[str]]]
        String to convert to list, list to pass through, or None for empty list.

    Returns
    -------
    List[str]
        List containing the input string(s), or empty list if input was None.

    Raises
    ------
    ValueError
        If input is not a string, list of strings, or None.
    """
    if input_string is None:
        return []
    elif isinstance(input_string, str):
        return [input_string]
    elif isinstance(input_string, list):
        return input_string
    else:
        raise ValueError("Input is neither a string or list of strings.")


def validate_inputs(
    input_value: Union[str, List[str], None],
    valid_options: Sequence[Any],
    input_name: str,
) -> None:
    """Validate that input values are in the list of valid options.

    Parameters
    ----------
    input_value : Union[str, List[str], None]
        Value(s) to validate, either a single string, list of strings, or None.
    valid_options : Sequence[Any]
        Allowed values for comparison. Items are stringified for validation.
    input_name : str
        Descriptive name of the input, used in error messages.

    Raises
    ------
    ValueError
        If any item in input_value is not found in valid_options.
    """
    # None handling: accept if None explicitly allowed, otherwise nothing to validate
    if input_value is None:
        if any(v is None for v in valid_options):
            return
        return

    input_list = convert_string_to_list(
        input_value
    )  # converts str->list, leaves list as-is

    # create a set of stringified valid options for robust comparison and a separate check for literal None
    valid_strs = {str(v) for v in valid_options if v is not None}

    for item in input_list:
        # allow literal None only if present in valid_options (rare since convert_string_to_list won't produce None)
        if item is None and any(v is None for v in valid_options):
            continue
        if str(item) not in valid_strs:
            raise ValueError(
                f"Invalid {input_name} '{item}'. Valid options are: {', '.join(map(str, valid_options))}"
            )


def create_raster(
    gdf: Union[
        gpd.GeoDataFrame, gpd.GeoSeries
    ],  # The GeoDataFrame containing the shapes to be rasterized
    value_column: str,  # The column name to be used for raster values
    raster_fn: Path,  # The filepath of the raster to be created
    aoi: gpd.GeoDataFrame,  # The GeoSeries containing the area of interest
    res: int,  # The resolution of the raster
    crs: str,  # The CRS of the raster
    all_touched: bool = False,  # If True, all pixels touched by geometries will be burned in. If false, only pixels whose center is within the polygon or that are selected by Bresenham’s line algorithm will be burned in.
) -> np.ndarray:
    """Rasterize vector geometries to a GeoTIFF file within an area of interest.

    Parameters
    ----------
    gdf : Union[ gpd.GeoDataFrame, gpd.GeoSeries ]
        Vector geometries to rasterize.
    value_column : str
        Column name from gdf containing values to burn into the raster.
    raster_fn : Path
        Output file path for the created GeoTIFF raster.
    aoi : gpd.GeoDataFrame
        Area of interest defining the raster extent and bounds.
    res : int
        Spatial resolution (pixel size) in CRS units.
    crs : str
        Coordinate reference system for the output raster.
    all_touched : bool, optional
        If True, burn all pixels touched by geometries. If False, burn only pixels
        whose center is within geometries (default is False).

    Returns
    -------
    np.ndarray
        The rasterized array that was written to the output file.
    """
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
        geometries = gdf.geometry
        values = gdf[value_column]
        # Ensure both geometries and values are always lists for zip
        if not isinstance(geometries, (list, tuple, np.ndarray, gpd.GeoSeries)):
            geometries = [geometries]
        if not isinstance(values, (list, tuple, np.ndarray, gpd.pd.Series)):
            values = [values]
        shapes = ((geom, value) for geom, value in zip(geometries, values))
        burned = features.rasterize(
            shapes=shapes,
            fill=0,
            out=out_arr,
            transform=out.transform,
            all_touched=all_touched,
        )
        out.write_band(1, burned)

    return out_arr


def quick_plot(
    type: str,  # The type of plot, either "shape" or "raster"
    file: Any,  #  The file to be plotted, which can be a GeoDataFrame for shapes or a NumPy array for rasters
    title: str,  # The title of the plot
    texc_file: Optional[
        str
    ] = None,  # The file containing the exclusion zones to be plotted, optional
    cmap: Optional[str] = None,  # The colormap to be used for rasters
    color_shape: bool = False,  # Whether to color the shapes based on their status
    ax: Optional[Axes] = None,  # The matplotlib axes to plot on, optional
) -> None:
    """Create a quick visualization plot for vector shapes or raster data.

    Parameters
    ----------
    type : str
        Type of plot: "shape" for vector data or "raster" for raster arrays.
    file : Any
        Data to plot. GeoDataFrame for shapes or NumPy array for rasters.
    title : str
        Title displayed on the plot.
    texc_file : Optional[str], optional
        Path to exclusion zones shapefile to overlay in grey (default is None).
    cmap : Optional[str], optional
        Colormap name for raster visualization (default is None).
    color_shape : bool, optional
        If True, color shapes by 'status' column (exc=red, res=orange, free=green).
        Default is False.
    ax : Optional[Axes], optional
        Matplotlib axes to plot on. If None, creates new figure (default is None).
    """
    if type == "shape":
        fig, ax = plt.subplots(figsize=(12, 8)) if ax is None else (None, ax)
        if texc_file:
            texc_shape = gpd.read_file(texc_file)
            texc_shape.plot(ax=ax, color="grey", lw=0)
        if color_shape:
            color_map = {
                "exc": "red",
                "res": "orange",
                "free": "green",
            }
            colors = file["status"].map(color_map)  # Map the status to the color_map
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


def format_p(p):
    """Format p-value with significance stars and remove leading zeros.

    Parameters
    ----------
    p : float or str
        P-value to format.

    Returns
    -------
    str
        Formatted p-value with significance indicators: *** (p<0.001), ** (p<0.01),
        * (p<0.05), or plain value without leading zero.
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

    ################################################################Toni


def ask(question: str, valid_list: List[str], v_name: str, silent: bool = False):
    """Prompt user for input and validate against a list of valid options.

    Parameters
    ----------
    question : str
        Question to display to the user.
    valid_list : List[str]
        List of valid input options (str or int elements).
    v_name : str
        Variable name for error messages.
    silent : bool, optional
        If True, suppress confirmation message (default is False).

    Returns
    -------
    str
        User's validated input choice.

    Raises
    ------
    TypeError
        If valid_list contains elements that are not str or int.
    SystemExit
        If user presses ESC or provides invalid input.
    """
    # Check that list elements in valid_list are either str or int and change int to str for answer to work
    for e in valid_list:
        if not isinstance(e, str) or isinstance(e, int):
            raise TypeError(f"List elements of valid_list have to be str or int.")
    valid_list = [str(e) for e in valid_list]

    a = input(f"{question}. Valid input: {valid_list}")

    if keyboard.is_pressed("esc"):
        print(f"\nOperation aborted by user.")
        sys.exit()

    if a in valid_list:
        if not silent:
            print(f"{a} was chosen.")
        return a
    else:
        print(
            f"Invalid Input: The variable {v_name} has to be one of {valid_list}, not {a}."
        )
        sys.exit()


def check_input(
    input_list: List[Optional[str]],
    name: str,
    input_v: Optional[Any] = None,
    question: Optional[Any] = None,
    ask_again: bool = False,
    include_all: bool = True,
    silent: bool = False,
    none_ok: bool = False,
    convert_to_str: bool = False,
):
    """Validate input or interactively prompt user to choose from valid options.

    Parameters
    ----------
    input_list : List[Optional[str]]
        List of valid options to choose from.
    name : str
        Descriptive name of the input for prompts and messages.
    input_v : Optional[Any], optional
        Value to validate. If None, prompts user interactively (default is None).
    question : Optional[Any], optional
        Custom question for user prompt (default is None).
    ask_again : bool, optional
        If True, allows multiple selections interactively (default is False).
    include_all : bool, optional
        If True, adds "all" as valid option to select all items (default is True).
    silent : bool, optional
        If True, suppress confirmation messages (default is False).
    none_ok : bool, optional
        If True, allows None as valid input (default is False).
    convert_to_str : bool, optional
        If True, convert single-item result to string (default is False).

    Returns
    -------
    List[str] or str or None
        Validated input(s). Returns list, string (if convert_to_str=True), or None.
    """
    # If input_variable is None, ask user to choose one from input_list
    # If ask_again is True (and silent is False), ask user again after input (does not work, if silent is True)
    # If 'all' is in input_list and chosen, return all elements of input_list
    # If input_v is 'all' or contains 'all', return all elements of input_list
    answer = []
    valid_list = [str(e) for e in input_list]

    if not question:
        question = f"Which {name} do you want to choose?"

    if include_all:
        if "all" not in input_list:
            valid_list = [*valid_list, "all"]

    if not input_v and not none_ok:
        while True:
            a = ask(
                question=question, valid_list=valid_list, v_name=name, silent=silent
            )

            if a == "all":
                answer = input_list
                break
            else:
                answer.append(a)

            if ask_again == True:
                a = ask(
                    question=f"Do you want to choose another option for {name}?",
                    valid_list=["y", "n"],
                    v_name="ask_again",
                    silent=True,
                )
                if a == "n":
                    break
            else:
                break
        if convert_to_str:
            answer = convert_list_to_str(answer)
        return answer

    # If input_variable has a value, check, if the value is valid (in the input_list)
    else:
        if input_v is None:
            print(f"{name} is None.")
            return input_v

        if type(input_v) != list:
            input_v = [input_v]

        for i in input_v:
            if i not in valid_list:
                print(
                    f"Invalid input: {i} is not a valid input for {name}. Input has to be one or more of: {valid_list}."
                )
                sys.exit()
            if "all" in input_v:
                input_v = input_list
        if convert_to_str:
            input_v = convert_list_to_str(input_v)
        return input_v


def convert_list_to_str(input_list: list) -> str:
    if not input_list:
        raise ValueError("Cannot convert an empty list to string.")
    if len(input_list) == 1:
        return str(input_list[0])
    else:
        raise ValueError(
            f"Cannot convert input to string because its length is greater than 1."
        )
