# main.py

import inspect
from typing import Dict

# custom data imports
from config import (
    energy,
    ingo_config,
    lauspree_config,
)

from config import Paths

# pipeline import
from pipeline import Pipeline

# custom class imports
from modules import Negotiation
from modules import Statistics
from modules import Cluster
from modules import Raster
from plots import Plotting
from modules import Restrictions
from modules import Data
from modules import LandscapeServices
from modules import ToniPlot


class Main:

    def __init__(
        self,
        region: str,
        short: str,
        crs: str,
        crs_name: str,
    ):
        self.region = region  # Full name of the region
        self.short = short  # Short name for the region
        self.crs = crs  # Coordinate Reference System
        self.crs_name = crs_name  # Name of the Coordinate Reference System
        self.paths = Paths(self.short)

        # Validate input files early to fail fast
        self.paths.validate_input_files()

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
        self.pipeline = Pipeline(default_kwargs=defaults)

        self.register_pipeline_steps()

    def register_pipeline_steps(self):
        """Automatically discover and register all @pipeline_step decorated methods.

        Introspects all module instances attached to the Main class (neg, stats, cluster,
        raster, plot, res, data, ls, toniplot) to find methods decorated with @pipeline_step.
        Registers each discovered method with the Pipeline instance, resolving dependency
        names by prefixing module-local dependencies with their module name (e.g., "method"
        becomes "module.method") while preserving cross-module dependencies (e.g., "other.method"
        remains unchanged). This enables automatic pipeline construction without manual
        step-by-step registration, maintaining the dependency graph declared in decorators.
        """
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
    region=ingo_config.name,
    short=ingo_config.short,
    crs=ingo_config.crs,
    crs_name=ingo_config.crs_name,
)

lauspree = Main(
    region=lauspree_config.name,
    short=lauspree_config.short,
    crs=lauspree_config.crs,
    crs_name=lauspree_config.crs_name,
)
