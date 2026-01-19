# config/ingo.py

from .models import RegionConfig

ingo_config = RegionConfig(
    name="Ingolstadt",
    short="ingo",
    crs="EPSG:25832",
    crs_name="ETRS 1989 UTM Zone 32N",
)
