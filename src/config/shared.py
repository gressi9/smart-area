# config/shared.py

from dataclasses import dataclass
from typing import Literal, List, Dict

# -----------------------------------------------------------------------------
# Shared project-wide constants
# -----------------------------------------------------------------------------

energy: List[str] = ["wind", "pv"]

scenarios: List[str] = ["nature"]

# Region -> scenario -> available distance shapefiles
# Example:
# "ingo": {
#     "nature": [
#         "SELQ_2410_wohnbauf_io_800.shp",
#         "SELQ_2413_wohnbauf_io_800.shp",
#     ],
# },
SCENARIO_DISTANCE_OVERRIDES: Dict[str, Dict[str, List[str]]] = {
    "ingo": {
        "-200": [
            "SELQ_2410_wohnbauf_io_800.shp",
            "SELQ_2413_wohnbauf_io_800.shp",
        ],
    },
}

PlotKind = Literal[
    "landscape",
    "category",
    "field",
    "id_nr",
    "cluster",
    "agreement",
    "match",
    "comparison",
    "restriction",
    "mean",
]

Level = Literal["base", "dissolved", "overlay", "merged"]
