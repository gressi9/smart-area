# config/shared.py

from dataclasses import dataclass
from typing import Literal, List, Dict

# -----------------------------------------------------------------------------
# Shared project-wide constants
# -----------------------------------------------------------------------------

energy: List[str] = ["wind", "pv"]

scenarios: List[str] = [
    "nature",
    "species",
    "aesthetic",
    "aesthetic+",
    "distance-400",
    "distance-500",
]

# Region -> scenario -> available distance shapefiles
# Example:
# "ingo": {
#     "nature": [
#         "SELQ_2410_wohnbauf_io_800.shp",
#         "SELQ_2413_wohnbauf_io_800.shp",
#     ],
# },
STANDARD_DISTANCE_FILES: Dict[str, List[str]] = {
    "ingo": [
        "SELQ_2410_wohnbauf_io_800.shp",
        "SELQ_2412_fbfp_800.shp",
        "SELQ_2413_fgn_io_800.shp",
    ],
    "lauspree": [
        "SELQ_2410_sie_1000m.shp",
    ],
}

SCENARIO_DISTANCE_OVERRIDES: Dict[str, Dict[str, List[str]]] = {
    "ingo": {
        "distance-400": [
            "SELQ_2410_wohnbauf_io_400.shp",
            "SELQ_2412_fbfp_400.shp",
            "SELQ_2413_fgn_io_400.shp",
        ],
    },
    "lauspree": {
        "distance-500": [
            "SELQ_2410_sie_500m.shp",
        ]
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
