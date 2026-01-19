# config/models.py

from dataclasses import dataclass
from .paths import Paths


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

    @property
    def paths(self) -> Paths:
        return Paths(self.short)
