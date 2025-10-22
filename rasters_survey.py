# rasters_survey.py

import glob
import os
import re
import time
import numpy as np
import pandas as pd
import rasterio as rio
import geopandas as gpd
from collections import defaultdict

from typing import Dict, List, TYPE_CHECKING, Optional, Union

if TYPE_CHECKING:
    from main import Main

# import custom utility functions
from utils import (
    convert_string_to_list,
    check_substring_list,
    check_existing_directory,
    create_raster,
    overwrite_check,
    quick_plot,
)

# import custom data and variables
from plotting_constants import (
    cmap_raster,
)

from surveydata_dicts import (
    attributes_dict,
    gis_dict,
)


class RastersSurvey:
    def __init__(self, main: "Main"):
        self.main = main

    def gis_means(
        self,
        group: str,
        slice_name: str = "landscapes",
        save: bool = False,
        printer: bool = False,
    ) -> pd.DataFrame:
        valid_groups = ["landscapes", "id"]
        if group not in valid_groups:
            raise ValueError(
                f"Invalid value for group: {group}.\n\nExpected one of {valid_groups}"
            )

        # melt the data and remap columns
        df_melted = self.main.data_analysis.melt_data(slice_name)
        df_melted[slice_name] = df_melted[slice_name].replace(
            gis_dict
        )  # re-map column names to short names (RTL, LAS...) for gis

        # drop attribute rows so only value rows are left
        columns_to_drop = [*attributes_dict.values()][1:]
        df_gis = df_melted.drop(columns_to_drop, axis=1)

        # group by columns
        groupby_cols = (
            ["ID", slice_name, "energy"] if group == "id" else [slice_name, "energy"]
        )

        # Calculate means of the grouped columns
        grouped_means = df_gis.groupby(groupby_cols).mean()

        # Drop 'ID' if group is 'landscapes'
        if group == "landscapes" and "ID" in grouped_means.columns:
            grouped_means = grouped_means.drop("ID", axis=1)

        if save:
            out_fn = self.main.outpaths["excel"]
            check_existing_directory(out_fn)
            grouped_means.to_excel(f"{out_fn}{self.main.short}_gis_means_{group}.xlsx")
        if printer:
            print(
                f"Mean suitability scores for landscapes by {group} in region {self.main.region}:\n{grouped_means}\n"
            )

        return grouped_means

    def rasterize(
        self,
        group: str,
        landscape_to_create: Optional[Union[str, List[str]]] = None,
        energy_to_create: Optional[Union[str, List[str]]] = None,
        id_to_create: Optional[Union[str, List[str]]] = None,
        slice_name: str = "landscapes",
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        valid_groups = ["landscapes", "id"]
        if group not in valid_groups:
            raise ValueError(
                f"Invalid value for energy: {group}.\n\nExpected one of {valid_groups}"
            )

        start_time = time.perf_counter()
        grouped_means = self.gis_means(group, slice_name)
        id_list = (
            grouped_means.index.get_level_values("ID").unique().tolist()
            if grouped_means.index.nlevels == 3
            else []
        )

        if landscape_to_create and not set(landscape_to_create).issubset(
            self.main.landscape_services.valid_ls_survey
        ):
            invalid_rasters = [
                raster
                for raster in landscape_to_create
                if raster not in self.main.landscape_services.valid_ls_survey
            ]
            raise ValueError(
                f"Invalid raster(s): {', '.join(invalid_rasters)}. Valid rasters are: {', '.join(self.main.landscape_services.valid_ls_survey)}."
            )

        for landscape in self.main.landscape_services.valid_ls_survey:
            # If `landscape_to_create` is None, process all raster
            # Otherwise, process only the raster in `landscape_to_create`
            if landscape_to_create and landscape not in landscape_to_create:
                continue

            for energy in self.main.energy:
                if energy_to_create and energy not in energy_to_create:
                    continue
                for i in id_list if id_list else [None]:
                    if id_to_create and i not in id_to_create:  # type: ignore
                        continue

                    print(
                        f"{landscape} {energy}: {grouped_means.xs(
                    (i, landscape, energy) if i else (landscape, energy)
                    ).iloc[0]}"
                    )

                    if i:
                        shape_fn = f"{self.main.outpaths['shape']}shape_id/{self.main.short}_ID{str(i)}_{energy}_{landscape}.shp"
                        save_fn = f"{self.main.outpaths['raster']}raster_id/single_value_raster/{self.main.short}_ID{str(i)}_{energy}_{landscape}.tif"
                        plot_title = f"Mean value for {landscape} and {energy} and ID{i} in {self.main.short}"

                    else:
                        shape_fn = f"{self.main.outpaths['shape']}shape_landscape/{self.main.short}_{energy}_{landscape}_mean.shp"
                        save_fn = f"{self.main.outpaths['raster']}raster_landscape/{self.main.short}_{energy}_{landscape}_mean.tif"
                        plot_title = f"Mean value for {landscape} and {energy} in {self.main.short}"

                    if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                        with rio.open(save_fn) as src:
                            raster = src.read(1)
                        if plotter:
                            quick_plot(
                                "raster",
                                raster,
                                plot_title,
                            )
                        continue

                    # actually creating file from here
                    start_time = time.perf_counter()
                    self.main.landscape_services.create_ls(
                        shapes_to_create=[landscape],
                        save=True,
                        plotter=False,
                        silent=True,
                        overwrite=False,
                        overwrite_all=False,
                    )
                    gdf = gpd.read_file(f"{self.main.outpaths['ls']}{landscape}.shp")
                    if landscape == "TIF":
                        gdf = gdf[
                            ~gdf["AREA_CODE"].isin([2510, 2511, 2512, 2513, 2519])
                        ]
                    if gdf.crs != self.main.crs:
                        gdf = gdf.to_crs(self.main.crs)

                    if "val_mean" not in gdf.columns:  # check if field exists
                        gdf["val_mean"] = None  # initialize field, float, two decimals
                        gdf["val_mean"] = gdf["val_mean"].astype("float64").round(2)

                    gdf["val_mean"] = grouped_means.xs(
                        (i, landscape, energy) if i else (landscape, energy)
                    ).iloc[0]

                    if save:
                        for out_fn in [shape_fn, save_fn]:
                            check_existing_directory(out_fn)
                        gdf.to_file(shape_fn, driver="ESRI Shapefile", mode="w")

                        aoi = gpd.read_file(
                            f"{self.main.filepaths['aoi']}"
                        )  # Load aoi shapefile for raster creating/saving
                        raster = create_raster(
                            gdf, "val_mean", save_fn, aoi, 100, self.main.crs
                        )
                        if plotter:
                            quick_plot("raster", raster, plot_title)
                    elif plotter:
                        # Try to load the raster from file if it exists
                        if os.path.exists(save_fn):
                            with rio.open(save_fn) as src:
                                raster = src.read(1)
                            quick_plot("raster", raster, plot_title)
                    print(
                        f"Done! Created file {save_fn.split('/')[-1]} and {shape_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
                    )

        end_time = time.perf_counter()
        print(
            f"+++ rasterize for {group} in region {self.main.region} completed in {end_time - start_time:0.2f} seconds +++"
        )

    def raster_mean(
        self,
        group: str,
        energy_to_create: Optional[Union[str, List[str]]] = None,
        id_to_create: Optional[Union[str, List[str]]] = None,
        slice_name: str = "landscapes",
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> Dict[str, np.ndarray]:
        energy_to_create = convert_string_to_list(energy_to_create)
        id_to_create = convert_string_to_list(id_to_create)
        start_time = time.perf_counter()
        valid_groups = ["landscapes", "id"]
        if group not in valid_groups:
            raise ValueError(
                f"Invalid value for energy: {group}.\n\nExpected one of {valid_groups}"
            )

        rasters_output = {}

        if group == "landscapes":
            raster_dir = f"{self.main.outpaths['raster']}raster_landscape/*.tif"
            raster_pathlist = glob.glob(raster_dir)

            dict_processing_loop = {
                energy: [k for k in raster_pathlist if energy in k]
                for energy in self.main.energy
            }

            for energy, paths_list in dict_processing_loop.items():
                if energy_to_create and energy not in energy_to_create:
                    continue
                save_fn = f"{self.main.outpaths['raster']}raster_final/{self.main.short}_landscapes_{energy}_mean.tif"
                plot_title = f"Suitability map for {energy} in {self.main.short}"

                if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                    with rio.open(save_fn) as src:
                        raster = src.read(1)
                    if plotter:
                        quick_plot("raster", raster, plot_title, cmap_raster)
                    rasters_output[energy] = raster
                    continue

                # actually creating file from here
                start_time_loop = time.perf_counter()
                self.rasterize(
                    group=group,
                    save=True,
                    plotter=False,
                    silent=True,
                    overwrite=overwrite_all,
                    overwrite_all=overwrite_all,
                )
                check, missing = check_substring_list(
                    self.main.landscape_services.valid_ls_survey, paths_list
                )
                if not check:
                    self.rasterize(
                        group=group,
                        landscape_to_create=missing,
                        energy_to_create=[energy],
                        save=True,
                        silent=True,
                        plotter=False,
                    )
                    paths_list = [k for k in glob.glob(raster_dir) if energy in k]

                rasters = [rio.open(path).read(1) for path in paths_list]

                out_mean = np.nanmean(rasters, axis=0)

                with rio.open(paths_list[0]) as src:
                    meta = src.meta.copy()

                if plotter:
                    quick_plot("raster", out_mean, plot_title, cmap_raster)
                if save:
                    check_existing_directory(save_fn)
                    with rio.open(save_fn, "w+", **meta) as dst:
                        dst.write(out_mean.astype(rio.float32), 1)

                end_time_loop = time.perf_counter()
                print(
                    f"file '{save_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds\n"
                )

                rasters_output[energy] = out_mean

        if group == "id":
            raster_dir = (
                f"{self.main.outpaths['raster']}raster_id/single_value_raster/*.tif"
            )
            raster_pathlist = glob.glob(raster_dir)
            id_list = [
                str(k)
                for k in self.main.data_analysis.df_survey.index.get_level_values("ID")
                .unique()
                .tolist()
            ]

            dict_processing_loop = {
                int(key): {
                    energy: [
                        k for k in raster_pathlist if energy in k and f"_ID{key}_" in k
                    ]
                    for energy in self.main.energy
                }
                for key in id_list
            }

            for i, energy_dict in dict_processing_loop.items():
                if id_to_create and str(i) not in id_to_create:
                    continue
                for energy, paths_list in energy_dict.items():
                    if energy_to_create and energy not in energy_to_create:
                        continue
                    save_fn = f"{self.main.outpaths['raster']}raster_id/{self.main.short}_ID{i}_{energy}_mean.tif"
                    plot_title = (
                        f"Suitability map for ID{i} and {energy} in {self.main.short}"
                    )

                    if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                        with rio.open(save_fn) as src:
                            raster = src.read(1)
                        if plotter:
                            quick_plot("raster", raster, plot_title, cmap_raster)
                        rasters_output[energy] = raster
                        continue

                    # actually creating file from here
                    start_time_loop = time.perf_counter()
                    paths_list = [
                        k for k in paths_list if energy in k and f"_ID{i}_" in k
                    ]
                    check, missing = check_substring_list(
                        self.main.landscape_services.valid_ls_survey, paths_list
                    )
                    if not check:
                        self.rasterize(
                            group=group,
                            landscape_to_create=missing,
                            energy_to_create=[energy],
                            id_to_create=[i],  # type: ignore
                            save=True,
                            silent=True,
                            plotter=False,
                        )
                        paths_list = [
                            k
                            for k in glob.glob(raster_dir)
                            if energy in k and f"_ID{i}_" in k
                        ]

                    rasters = [
                        rio.open(path).read(1)
                        for path in paths_list
                        if energy in path and f"_ID{i}_" in path
                    ]

                    out_mean = np.nanmean(rasters, axis=0)

                    with rio.open(paths_list[0]) as src:
                        meta = src.meta.copy()
                    if plotter:
                        quick_plot("raster", out_mean, plot_title, cmap_raster)
                    if save:
                        check_existing_directory(save_fn)
                        with rio.open(save_fn, "w+", **meta) as dst:
                            dst.write(out_mean.astype(rio.float32), 1)

                    end_time_loop = time.perf_counter()
                    print(
                        f"file '{save_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds\n"
                    )

                    rasters_output[energy] = out_mean

        return rasters_output

    def raster_mean_subset_by_id(
        self,
        data: str,
        column: Optional[str] = None,
        linkage: str = "ward",
        subset_to_create: Optional[List[str]] = None,
        energy_to_create: Optional[List[str]] = None,
        slice_name: str = "landscapes",
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        valid_data = ["cluster", "columns"]
        if data not in valid_data:
            raise ValueError(
                f"Invalid value for 'data': {data}.\n\nExpected one of {valid_data}"
            )

        if data == "cluster":
            subsets = [*self.main.clusters.get_cluster_ids(slice_name, linkage).keys()]
            id_lists = [
                *self.main.clusters.get_cluster_ids(slice_name, linkage).values()
            ]

        if data == "columns":
            valid_columns = {"field", "category"}
            if column not in valid_columns:
                raise ValueError(
                    f"Invalid value for 'column': {column}\n\nExpected one of {valid_columns}"
                )
            subsets = [*self.main.data_analysis.subset_id(column).keys()]
            id_lists = [*self.main.data_analysis.subset_id(column).values()]

        if subset_to_create and subset_to_create not in subsets:
            raise ValueError(
                f"Invalid value for 'subset_to_create': {subset_to_create}\n\nExpected one of {subsets}"
            )

        raster_dir = f"{self.main.outpaths['raster']}raster_id/*.tif"
        raster_pathlist = glob.glob(raster_dir)

        # creating a defaultdict for each subset with the following structure: {subset: default: []}, so it can be filled with energy and id lists in the next step
        dict_processing_loop = {subset: defaultdict(list) for subset in subsets}
        # filling the defaultdicts with data
        for subset in subsets:
            for energy in self.main.energy:
                for i in id_lists[subsets.index(subset)]:
                    dict_processing_loop[subset][energy].extend(
                        k for k in raster_pathlist if energy in k and f"_ID{i}_" in k
                    )

        for subset, energy_dict in dict_processing_loop.items():
            if subset_to_create and subset not in subset_to_create:
                continue
            for energy, paths_list in energy_dict.items():
                if energy_to_create and energy not in energy_to_create:
                    continue

                if data == "cluster":
                    save_fn = f"{self.main.outpaths['raster']}raster_cluster/{self.main.short}_cluster{subset}_{energy}_mean.tif"
                    plot_title = f"Suitability map for Cluster {int(subset)+1} and {energy} in {self.main.short}"
                if data == "columns":
                    save_fn = f"{self.main.outpaths['raster']}raster_subset/{column}/{self.main.short}_{subset}_{energy}_mean.tif"
                    plot_title = f"Suitability map for group {subset} and {energy} in {self.main.short}"

                if not overwrite_check(save_fn, silent, overwrite, overwrite_all):
                    with rio.open(save_fn) as src:
                        raster = src.read(1)
                    if plotter:
                        quick_plot("raster", raster, plot_title, cmap_raster)
                    continue

                # actually creating file from here
                start_time_loop = time.perf_counter()

                check_list = ["_ID" + k + "_" for k in id_lists[subsets.index(subset)]]
                check, missing = check_substring_list(check_list, paths_list)
                missing = [re.sub(r"_ID(\d+)_", r"\1", k) for k in missing]
                if not check:
                    self.raster_mean(
                        group="id",
                        energy_to_create=energy,
                        id_to_create=missing,
                        save=True,
                        plotter=False,
                        silent=True,
                        overwrite=overwrite,
                    )
                    paths_list = [
                        k
                        for k in glob.glob(raster_dir)
                        for i in id_lists[subsets.index(subset)]
                        if energy in k and f"_ID{i}_" in k
                    ]
                rasters = [
                    rio.open(path).read(1) for path in paths_list if energy in path
                ]

                out_mean = np.nanmean(rasters, axis=0)

                with rio.open(paths_list[0]) as src:
                    meta = src.meta.copy()
                if plotter:
                    quick_plot("raster", out_mean, plot_title, cmap_raster)
                if save:
                    check_existing_directory(save_fn)
                    with rio.open(save_fn, "w+", **meta) as dst:
                        dst.write(out_mean.astype(rio.float32), 1)

                end_time_loop = time.perf_counter()
                print(
                    f"file '{save_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds\n"
                )
