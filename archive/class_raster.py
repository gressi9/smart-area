# -*- coding: utf-8 -*-
"""
Created on Tue Jun 25 15:46:02 2024

@author: gresshlu
"""

from collections import defaultdict
import re
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio as rio
from rasterio import features
from rasterio import transform
import glob
import time
from typing import Dict, List

from class_cluster import Cluster


class Raster(Cluster):
    # class variables (callable with self.)

    def __init__(
        self,
        filepaths: Dict[str, str],
        region: str,
        short: str,
        crs: str,
        outpaths: Dict[str, str],
        slices=None,
    ):
        super().__init__(filepaths, region, short, crs, outpaths, slices=None)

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
        df_melted = self.melt_data(slice_name)
        df_melted[slice_name] = df_melted[slice_name].replace(
            self.gis_dict
        )  # re-map column names to short names (RTL, LAS...) for gis

        # drop attribute rows so only value rows are left
        columns_to_drop = [*self.attributes_dict.values()][1:]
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
            out_fn = self.outpaths["excel"]
            self.check_existing_directory(out_fn)
            grouped_means.to_excel(f"{out_fn}{self.short}_gis_means_{group}.xlsx")
        if printer:
            print(
                f"Mean suitability scores for landscapes by {group} in region {self.region}:\n{grouped_means}\n"
            )

        return grouped_means

    def create_raster(self, gdf, raster_fn, aoi, res, crs):
        xmin, ymin, xmax, ymax = (
            aoi.total_bounds
        )  # get maximum outer bounds of region from aoi shapefile
        w = (xmax - xmin) // res
        h = (ymax - ymin) // res

        out_meta = {
            "driver": "GTiff",
            "dtype": "float32",
            "height": h,
            "width": w,
            "nodata": np.nan,
            "count": 1,
            "crs": crs,
            "transform": transform.from_bounds(xmin, ymin, xmax, ymax, w, h),
            "compress": "lzw",
        }

        with rio.open(raster_fn, "w+", **out_meta) as out:
            out_arr = out.read(1)
            shapes = ((geom, value) for geom, value in zip(gdf.geometry, gdf.val_mean))
            burned = features.rasterize(
                shapes=shapes, fill=0, out=out_arr, transform=out.transform
            )
            out.write_band(1, burned)

        return out_arr

    def rasterize(
        self,
        group: str,
        landscape_to_create: List[str] = None,
        energy_to_create: List[str] = None,
        id_to_create: List[str] = None,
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
            self.valid_ls_survey
        ):
            invalid_rasters = [
                raster
                for raster in landscape_to_create
                if raster not in self.valid_ls_survey
            ]
            raise ValueError(
                f"Invalid raster(s): {', '.join(invalid_rasters)}. Valid rasters are: {', '.join(self.valid_ls_survey)}."
            )

        for landscape in self.valid_ls_survey:
            # If `landscape_to_create` is None, process all raster
            # Otherwise, process only the raster in `landscape_to_create`
            if landscape_to_create and landscape not in landscape_to_create:
                continue

            for energy in self.energy:
                if energy_to_create and energy not in energy_to_create:
                    continue
                for i in id_list if id_list else [None]:
                    if id_to_create and i not in id_to_create:
                        continue

                    if i:
                        shape_fn = f"{self.outpaths['shape']}shape_id/{self.short}_ID{str(i)}_{energy}_{landscape}.shp"
                        save_fn = f"{self.outpaths['raster']}raster_id/single_value_raster/{self.short}_ID{str(i)}_{energy}_{landscape}.tif"
                        plot_title = f"Mean value for {landscape} and {energy} and ID{i} in {self.short}"

                    else:
                        shape_fn = f"{self.outpaths['shape']}shape_landscape/{self.short}_{energy}_{landscape}_mean.shp"
                        save_fn = f"{self.outpaths['raster']}raster_landscape/{self.short}_{energy}_{landscape}_mean.tif"
                        plot_title = (
                            f"Mean value for {landscape} and {energy} in {self.short}"
                        )

                    if not self.overwrite_check(save_fn, silent, overwrite):
                        with rio.open(save_fn) as src:
                            raster = src.read(1)
                        if plotter:
                            self.quick_plot("raster", raster, plot_title)
                        continue

                    # actually creating file from here
                    start_time = time.perf_counter()
                    self.create_ls(
                        shapes_to_create=[landscape],
                        save=True,
                        plotter=False,
                        silent=True,
                        overwrite=overwrite_all,
                    )
                    gdf = gpd.read_file(f"{self.outpaths['ls']}{landscape}.shp")
                    if landscape == "TIF":
                        gdf = gdf[
                            ~gdf["AREA_CODE"].isin([2510, 2511, 2512, 2513, 2519])
                        ]
                    if gdf.crs != self.crs:
                        gdf = gdf.to_crs(self.crs)

                    if "val_mean" not in gdf.columns:  # check if field exists
                        gdf["val_mean"] = None  # initialize field, float, two decimals
                        gdf["val_mean"] = gdf["val_mean"].astype("float64").round(2)

                    gdf["val_mean"] = grouped_means.xs(
                        (i, landscape, energy) if i else (landscape, energy)
                    ).iloc[0]

                    if save:
                        for out_fn in [shape_fn, save_fn]:
                            self.check_existing_directory(out_fn)
                        gdf.to_file(shape_fn, driver="ESRI Shapefile", mode="w")

                        aoi = gpd.read_file(
                            f"{self.filepaths['aoi']}"
                        )  # Load aoi shapefile for raster creating/saving
                        raster = self.create_raster(gdf, save_fn, aoi, 100, self.crs)
                    if plotter:
                        self.quick_plot("raster", raster, plot_title)
                    print(
                        f"Done! Created file {save_fn.split('/')[-1]} and {shape_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
                    )

        end_time = time.perf_counter()
        print(
            f"+++ rasterize for {group} in region {self.region} completed in {end_time - start_time:0.2f} seconds +++"
        )

    def raster_mean(
        self,
        group: str,
        energy_to_create: List[str] = None,
        id_to_create: List[str] = None,
        slice_name: str = "landscapes",
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        start_time = time.perf_counter()
        valid_groups = ["landscapes", "id"]
        if group not in valid_groups:
            raise ValueError(
                f"Invalid value for energy: {group}.\n\nExpected one of {valid_groups}"
            )

        cmap = "RdYlGn"

        if group == "landscapes":
            raster_dir = f"{self.outpaths['raster']}raster_landscape/*.tif"
            raster_pathlist = glob.glob(raster_dir)

            dict_processing_loop = {
                energy: [k for k in raster_pathlist if energy in k]
                for energy in self.energy
            }

            for energy, paths_list in dict_processing_loop.items():
                if energy_to_create and energy not in energy_to_create:
                    continue
                save_fn = f"{self.outpaths['raster']}raster_final/{self.short}_landscapes_{energy}_mean.tif"
                plot_title = f"Suitability map for {energy} in {self.short}"

                if not self.overwrite_check(save_fn, silent, overwrite):
                    with rio.open(save_fn) as src:
                        raster = src.read(1)
                    if plotter:
                        self.quick_plot("raster", raster, plot_title, cmap)
                    continue

                # actually creating file from here
                start_time_loop = time.perf_counter()
                if overwrite_all:
                    self.rasterize(
                        group=group,
                        save=True,
                        plotter=False,
                        silent=True,
                        overwrite=overwrite_all,
                    )
                check, missing = self.check_substring_list(
                    self.valid_ls_survey, paths_list
                )
                if not check:
                    self.rasterize(
                        group=group,
                        raster_to_create=missing,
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
                    self.quick_plot("raster", out_mean, plot_title, cmap)
                if save:
                    self.check_existing_directory(save_fn)
                    with rio.open(save_fn, "w+", **meta) as dst:
                        dst.write(out_mean.astype(rio.float32), 1)

                end_time_loop = time.perf_counter()
                print(
                    f"file '{save_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds\n"
                )

        if group == "id":
            raster_dir = f"{self.outpaths['raster']}raster_id/single_value_raster/*.tif"
            raster_pathlist = glob.glob(raster_dir)
            id_list = [
                str(k)
                for k in self.df_survey.index.get_level_values("ID").unique().tolist()
            ]

            dict_processing_loop = {
                int(key): {
                    energy: [
                        k for k in raster_pathlist if energy in k and f"_ID{key}_" in k
                    ]
                    for energy in self.energy
                }
                for key in id_list
            }

            for i, energy_dict in dict_processing_loop.items():
                if id_to_create and str(i) not in id_to_create:
                    continue
                for energy, paths_list in energy_dict.items():
                    if energy_to_create and energy not in energy_to_create:
                        continue
                    save_fn = f"{self.outpaths['raster']}raster_id/{self.short}_ID{i}_{energy}_mean.tif"
                    plot_title = (
                        f"Suitability map for ID{i} and {energy} in {self.short}"
                    )

                    if not self.overwrite_check(save_fn, silent, overwrite):
                        with rio.open(save_fn) as src:
                            raster = src.read(1)
                        if plotter:
                            self.quick_plot("raster", raster, plot_title, cmap)
                        continue

                    # actually creating file from here
                    start_time_loop = time.perf_counter()
                    paths_list = [
                        k for k in paths_list if energy in k and f"_ID{i}_" in k
                    ]
                    if overwrite_all:
                        self.rasterize(
                            group=group,
                            save=True,
                            plotter=False,
                            silent=True,
                            overwrite=overwrite_all,
                        )
                    check, missing = self.check_substring_list(
                        self.valid_ls_survey, paths_list
                    )
                    if not check:
                        self.rasterize(
                            group=group,
                            landscape_to_create=missing,
                            energy_to_create=[energy],
                            id_to_create=[i],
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
                        self.quick_plot("raster", out_mean, plot_title, cmap)
                    if save:
                        self.check_existing_directory(save_fn)
                        with rio.open(save_fn, "w+", **meta) as dst:
                            dst.write(out_mean.astype(rio.float32), 1)

                    end_time_loop = time.perf_counter()
                    print(
                        f"file '{save_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds\n"
                    )

        end_time = time.perf_counter()
        print(
            f"+++ raster mean for {group} in region {self.region} completed in {end_time - start_time:0.2f} seconds +++"
        )

    def raster_mean_subset_by_id(
        self,
        data: str,
        column: str = None,
        linkage: str = "ward",
        subset_to_create: List[str] = None,
        energy_to_create: List[str] = None,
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
            subsets = [*self.get_cluster_ids(slice_name, linkage).keys()]
            id_lists = [*self.get_cluster_ids(slice_name, linkage).values()]

        if data == "columns":
            valid_columns = {"field", "category"}
            if column not in valid_columns:
                raise ValueError(
                    f"Invalid value for 'column': {column}\n\nExpected one of {valid_columns}"
                )
            subsets = [*self.subset_id(column).keys()]
            id_lists = [*self.subset_id(column).values()]

        if subset_to_create and subset_to_create not in subsets:
            raise ValueError(
                f"Invalid value for 'subset_to_create': {subset_to_create}\n\nExpected one of {subsets}"
            )

        raster_dir = f"{self.outpaths['raster']}raster_id/*.tif"
        raster_pathlist = glob.glob(raster_dir)
        cmap = "RdYlGn"

        # creating a defaultdict for each subset with the following structure: {subset: default: []}, so it can be filled with energy and id lists in the next step
        dict_processing_loop = {subset: defaultdict(list) for subset in subsets}
        # filling the defaultdicts with data
        for subset in subsets:
            for energy in self.energy:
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
                    save_fn = f"{self.outpaths['raster']}raster_cluster/{self.short}_cluster{subset}_{energy}_mean.tif"
                    plot_title = f"Suitability map for Cluster {int(subset)+1} and {energy} in {self.short}"
                if data == "columns":
                    save_fn = f"{self.outpaths['raster']}raster_subset/{column}/{self.short}_{subset}_{energy}_mean.tif"
                    plot_title = f"Suitability map for group {subset} and {energy} in {self.short}"

                if not self.overwrite_check(save_fn, silent, overwrite):
                    with rio.open(save_fn) as src:
                        raster = src.read(1)
                    if plotter:
                        self.quick_plot("raster", raster, plot_title, cmap)
                    continue

                # actually creating file from here
                start_time_loop = time.perf_counter()
                if overwrite_all:
                    self.raster_mean(
                        group="id",
                        save=True,
                        plotter=False,
                        silent=True,
                        overwrite=overwrite_all,
                    )
                check_list = ["_ID" + k + "_" for k in id_lists[subsets.index(subset)]]
                check, missing = self.check_substring_list(check_list, paths_list)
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
                    self.quick_plot("raster", out_mean, plot_title, cmap)
                if save:
                    self.check_existing_directory(save_fn)
                    with rio.open(save_fn, "w+", **meta) as dst:
                        dst.write(out_mean.astype(rio.float32), 1)

                end_time_loop = time.perf_counter()
                print(
                    f"file '{save_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds\n"
                )


filepaths_lauspree = {
    "lq_table": "X:/SmartArea/Tabellen/LQ_lauspree.xlsx",
    "shapes": "X:/SmartArea/Shapes/lauspree/*.shp",
    "csv": "X:/SmartArea/Tabellen/lauspree_complete.csv",
    "aoi": "X:/SmartArea/python/gis_source/lauspree/aoi.shp",
}
outpaths_lauspree = {
    "lq": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_lq/",
    "ls": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_ls/",
    "full": "X:/SmartArea/python/gis_export/lauspree/lq/",
    "excel": "X:/SmartArea/python/data_export/excel/",
    "shape": "X:/SmartArea/python/gis_export/lauspree/survey/shapes/",
    "raster": "X:/SmartArea/python/gis_export/lauspree/survey/raster/",
}
lauspree = Raster(
    filepaths=filepaths_lauspree,
    region="Lausitz-Spreewald",
    short="lauspree",
    crs="epsg:25833",
    outpaths=outpaths_lauspree,
)

filepaths_ingo = {
    "lq_table": "X:/smartArea/Tabellen/LQ_ingo.xlsx",
    "shapes": "X:/SmartArea/Shapes/ingo/*.shp",
    "csv": "X:/SmartArea/Tabellen/ingo_complete.csv",
    "aoi": "X:/SmartArea/python/gis_source/ingo/aoi.shp",
}
outpaths_ingo = {
    "lq": "X:/SmartArea/python/gis_export/ingo/lq/shapes_lq/",
    "ls": "X:/SmartArea/python/gis_export/ingo/lq/shapes_ls/",
    "full": "X:/SmartArea/python/gis_export/ingo/lq/",
    "excel": "X:/SmartArea/python/data_export/excel/",
    "shape": "X:/SmartArea/python/gis_export/ingo/survey/shapes/",
    "raster": "X:/SmartArea/python/gis_export/ingo/survey/raster/",
}
ingo = Raster(
    filepaths=filepaths_ingo,
    region="Ingolstadt",
    short="ingo",
    crs="epsg:25832",
    outpaths=outpaths_ingo,
)

# lauspree.rasterize("id", ["TIF"], save=True, overwrite=True)
# ingo.rasterize("id", ["TIF"], save=True, overwrite=True)

# lauspree.raster_mean("id", save=True, overwrite=True)
# ingo.raster_mean("id", save=True, overwrite=True)

# ingo.raster_mean_subset_by_id("columns", "field", subset_to_create='Natur- und Artenschutz', save=True, overwrite=True)
# lauspree.raster_mean_subset_by_id("columns", "field", subset_to_create='Natur- und Artenschutz', save=True, overwrite=True)
