# config/models.py

from dataclasses import dataclass
from typing import Dict


@dataclass
class RegionConfig:
    """
    Strongly typed region configuration.
    Prevents missing keys and improves IDE support.
    """

    name: str
    short: str
    crs: str
    crs_name: str
    filepaths: Dict[str, str]
    outpaths: Dict[str, str]
