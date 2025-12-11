# main.py

import inspect
from typing import Dict

# custom data imports
from config import (
    energy,
    ingo_config,
    lauspree_config,
)

# pipeline import
from pipeline import Pipeline

# custom class imports
from modules.negotiation import Negotiation
from modules.stats import Statistics
from modules.cluster import Cluster
from modules.raster import Raster
from plots.plotting import Plotting
from modules.restrictions import Restrictions
from modules.data import Data
from modules.landscape_services import LandscapeServices
from modules.toniplot import Plotting as ToniPlot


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
        self.neg = Negotiation(self)
        self.stats = Statistics(self)
        self.cluster = Cluster(self)
        self.raster = Raster(self)
        self.plot = Plotting(self)
        self.res = Restrictions(self)
        self.data = Data(self)
        self.ls = LandscapeServices(self)
        self.toniplot = ToniPlot(self)

        # include all attributes from Main in pipeline kwargs for resolving placeholders from main.py
        defaults = {
            "region": self.region,
            "short": self.short,
            "crs": self.crs,
            "crs_name": self.crs_name,
        }
        # flatten outpaths entries like "restriction"
        defaults.update({f"{k}_path": v for k, v in self.outpaths.items()})
        defaults.update({f"{k}_path": v for k, v in self.filepaths.items()})
        self.pipeline = Pipeline(default_kwargs=defaults)

        self.register_pipeline_steps()

    def register_pipeline_steps(self):
        """Automatically finds and registers decorated pipeline methods."""
        for module_name, module in inspect.getmembers(self):
            # Skip non-objects or built-in attributes
            if module_name.startswith("__"):
                continue

            # Check if the object has at least one @pipeline_step method
            pipeline_methods = [
                (attr_name, getattr(module, attr_name))
                for attr_name in dir(module)
                if getattr(getattr(module, attr_name), "_is_pipeline_step", False)
            ]

            if not pipeline_methods:
                continue  # Skip if module has no pipeline steps

            # Register each step
            for attr_name, method in pipeline_methods:
                step_name = f"{module_name}.{attr_name}"
                output = method._pipeline_output
                deps = method._pipeline_deps
                resolved_deps = []
                for d in deps:
                    dep_name = d["name"]

                    # ✅ Only prefix if dependency is local (no dot)
                    if "." not in dep_name:
                        dep_name = f"{module_name}.{dep_name}"

                    resolved_deps.append({"name": dep_name, "args": d.get("args")})
                self.pipeline.add_step(
                    step_name, method, output=output, deps=resolved_deps
                )

    ### CLASS VARIABLES ###
    energy = energy


ingo = Main(
    filepaths=ingo_config.filepaths,
    region=ingo_config.name,
    short=ingo_config.short,
    crs=ingo_config.crs,
    crs_name=ingo_config.crs_name,
    outpaths=ingo_config.outpaths,
)

lauspree = Main(
    filepaths=lauspree_config.filepaths,
    region=lauspree_config.name,
    short=lauspree_config.short,
    crs=lauspree_config.crs,
    crs_name=lauspree_config.crs_name,
    outpaths=lauspree_config.outpaths,
)
