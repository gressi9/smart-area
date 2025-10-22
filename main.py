# main.py

from typing import Dict

# custom data imports
from config import (
    filepaths_ingo,
    outpaths_ingo,
    filepaths_lauspree,
    outpaths_lauspree,
    energy,
)

# custom class imports
from negotiation_utils import NegotiationUtils
from statistics_utils import StatisticsUtils
from clusters import Clusters
from rasters_survey import RastersSurvey
from plotting import Plotting
from restrictions_utils import RestrictionsUtils
from data_analysis import DataAnalysis
from landscape_services import LandscapeServices


class Main:

    def __init__(
        self,
        filepaths: Dict[str, str],
        region: str,
        short: str,
        crs: str,
        crs_name: str,
        outpaths: Dict[str, str],
    ):
        self.filepaths = filepaths  # Filepaths for the region
        self.region = region  # Full name of the region
        self.short = short  # Short name for the region
        self.crs = crs  # Coordinate Reference System
        self.crs_name = crs_name  # Name of the Coordinate Reference System
        self.outpaths = outpaths  # Output filepaths for the region

        # custom class functions
        self.negotiation_utils = NegotiationUtils(self)
        self.statistics_utils = StatisticsUtils(self)
        self.clusters = Clusters(self)
        self.rasters_survey = RastersSurvey(self)
        self.plotting = Plotting(self)
        self.restrictions = RestrictionsUtils(self)
        self.data_analysis = DataAnalysis(self)
        self.landscape_services = LandscapeServices(self)

    ### CLASS VARIABLES ###
    energy = energy


ingo = Main(
    filepaths=filepaths_ingo,
    region="Ingolstadt",
    short="ingo",
    crs="EPSG:25832",
    crs_name="ETRS 1989 UTM Zone 32N",
    outpaths=outpaths_ingo,
)

lauspree = Main(
    filepaths=filepaths_lauspree,
    region="Lausitz-Spreewald",
    short="lauspree",
    crs="EPSG:25833",
    crs_name="ETRS 1989 UTM Zone 33N",
    outpaths=outpaths_lauspree,
)

# lauspree.statistics_utils.boxplot_landscapes(
#     region_to_compare=ingo,
#     energy="pv",
#     save=False,
#     language="en",
#     correction_method="fdr_bh",
#     plot_type="grouped",
# )

# lauspree.plotting.plot_energy_comparison(
#     input_data="shape",
#     restriction="merged",
#     level="full",
#     region_title=False,
#     save=False,
#     language="de",
# )

# lauspree.plotting.plot("raster", "wind", language="de", save=True)
# ingo.plotting.plot(
#     "shape", "pv", restriction="res", level="overlay", language="de", save=True
# )
# ingo.plotting.plot(
#     "shape", "pv", restriction="exc", level="overlay", language="de", save=True
# )
# ingo.plotting.plot(
#     "shape", "pv", restriction="merged", level="full", language="de", save=True
# )


# ingo.get_area_codes_restriction(scenario="nature", printer=True)

# ingo.select_restrictions_shape(
#     energy="pv",
#     scenario="nature",
#     restrictions=["exc", "res", "free"],
#     save=True,
#     plotter=True,
#     silent=False,
#     overwrite=True,
#     overwrite_all=False,
# )

# ingo.dissolve_shp(
#     energy="pv",
#     scenario="nature",
#     restrictions=["exc", "res", "free"],
#     save=True,
#     plotter=True,
#     silent=False,
#     overwrite=True,
#     overwrite_all=False,
# )

# ingo.overlay_shapes_restriction(
#     energy="pv",
#     scenario="nature",
#     restrictions=["exc", "res", "free"],
#     save=True,
#     plotter=True,
#     silent=False,
#     overwrite=True,
#     overwrite_all=False,
# )

# ingo.merge_full_restriction_map(
#     energy="pv",
#     scenario="nature",
#     save=True,
#     plotter=True,
#     silent=False,
#     overwrite=True,
#     overwrite_all=False,
# )
# ingo.create_pv_centroids(
#     scenario="nature",
#     save=True,
#     plotter=True,
# )

ingo.data_analysis.subset_id(column="field", printer=True)

ingo.data_analysis.samplesize
