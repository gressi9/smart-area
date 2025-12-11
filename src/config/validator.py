# config/validator.py

import os
from glob import glob

from .models import RegionConfig


def validate_region_config(cfg: RegionConfig) -> None:
    """
    Fail fast if required paths are missing.
    This prevents wasting time deep inside the pipeline.
    """

    missing = []

    for key, path in cfg.filepaths.items():
        if path:
            if "*" in path:
                # check if any file matches:
                if not glob(path):
                    missing.append(f"[filepaths] {key} -> {path}")
            else:
                if not os.path.exists(path):
                    missing.append(f"[filepaths] {key} -> {path}")
        else:
            missing.append(f"[filepaths] {key} -> {path}")

    # We normally do NOT require outpaths to exist because they are created in runtime

    if missing:
        raise FileNotFoundError(
            "Invalid region configuration. Missing files:\n" + "\n".join(missing)
        )
