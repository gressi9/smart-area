# config/shared.py

from dataclasses import dataclass
from typing import Literal, List

# -----------------------------------------------------------------------------
# Shared project-wide constants
# -----------------------------------------------------------------------------

energy: List[str] = ["wind", "pv"]

scenarios: List[str] = ["nature"]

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
