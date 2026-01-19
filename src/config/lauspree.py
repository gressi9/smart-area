# config/lauspree.py

from .models import RegionConfig

lauspree_config = RegionConfig(
    name="Lausitz-Spreewald",
    short="lauspree",
    crs="EPSG:25833",
    crs_name="ETRS 1989 UTM Zone 33N",
)
