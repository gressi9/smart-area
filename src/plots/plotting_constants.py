# plotting_constants.py

from pathlib import Path
from typing import Dict, Optional, Tuple, Union
import matplotlib.colors as mcolors

from config.paths import ROOT

# resolution for plots
dpi: int = 1200

# colors and colormaps for plots
color_wind: str = "#1B58E9"  # blue color for wind
color_pv: str = "#E9AC1A"  # orange color for pv
wind_zone_color: str = "#1B58E9"  # light blue for wind zones
cmap_raster: str = "RdYlGn"  # colormap for raster plots
cmap_restrictions = {
    "exc": "#C00505",
    "res": "#FDC000",
    "free": "#09B054",
}

category_colors = {
    # Exclusion areas (1x) - Strong reds/oranges
    11: "#FC3B09",
    12: "#FE7C0A",
    13: "#FFAC12",
    # Restricted areas (2x) - Warm oranges/yellows
    21: "#FAD713",
    22: "#F2FE1E",
    23: "#B8DC1B",
    # Free areas (3x) - Greens
    31: "#7DB810",
    32: "#3B950E",
    33: "#007206",
}

# filepaths for plotting
fp_north_arrow: Path = ROOT / "gis_source/north_arrow.png"
fp_shape_ger: Path = ROOT / "gis_source/ger.shp"

# fontsizes
fontsizes_cluster: Dict[str, int] = {
    "title": 10,
    "suptitle": 11,
    "yticks": 9,
    "ylabel": 9,
    "legend": 9,
}

fontsizes_map: Dict[str, int] = {
    "title": 20,
    "suptitle": 22,
    "legend": 16,
    "colorbar_ticks": 16,
    "colorbar_label": 16,
    "scalebar": 16,
    "crs_annotate": 9,
    "city_labels": 16,
}

fontsizes_lq_plots: Dict[str, int] = {
    "title": 20,
    "legend": 14,
    "colorbar_ticks": 16,
    "colorbar_label": 16,
    "scalebar": 16,
    "crs_annotate": 6,
    "city_labels": 15,
}


# colormap creation function
def colormap_agreement(style: Optional[str]):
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

    else:
        cmap = cmap_raster
        vmin = 0
        vmax = 100
        norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)  # type: ignore

    return cmap, norm
