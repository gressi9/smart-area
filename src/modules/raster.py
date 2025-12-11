# modules/raster.py

import glob
import numpy as np
import pandas as pd
import rasterio as rio
import geopandas as gpd

from typing import Dict, List, TYPE_CHECKING, Optional, Union

if TYPE_CHECKING:
    from src.main import Main

# import custom utility functions
from pipeline import pipeline_step
from core.utils import (
    convert_string_to_list,
    create_raster,
    quick_plot,
    validate_inputs,
    make_path,
)

# import custom data and variables
from plots.plotting_constants import (
    cmap_raster,
)
from core.survey import mappings


class Raster:
    def __init__(self, main: "Main"):
        self.main = main

    def gis_means(
        self,
        group: str,
        slice_name: str = "landscapes",
        save: bool = False,
        printer: bool = False,
    ) -> pd.DataFrame:
        validate_inputs(
            group,
            ["landscapes", "id"],
            "group",
        )

        # melt the data and remap columns
        df_melted = self.main.data.melt_data(slice_name)
        df_melted[slice_name] = df_melted[slice_name].replace(
            mappings.Landscapes.GIS
        )  # re-map column names to short names (RTL, LAS...) for gis

        # drop attribute rows so only value rows are left
        columns_to_drop = [*mappings.Attributes.COLUMNS.values()][1:]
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

        save_fn = make_path(
            self.main.outpaths,
            "excel",
            f"{self.main.short}_gis_means_{group}",
            "xlsx",
        )

        if save:
            grouped_means.to_excel(save_fn)
        if printer:
            print(
                f"Mean suitability scores for landscapes by {group} in region {self.main.region}:\n{grouped_means}\n"
            )

        return grouped_means

    def _rasterize_output(
        self,
        group: str,
        energy: str,
        ls_to_rasterize=None,
        id_to_rasterize=None,
        slice_name: str = "landscapes",
        **kwargs,
    ):
        """
        Lightweight: return expected dict of raster file paths without reading files.
        Uses same naming convention as rasterize.
        """
        validate_inputs(
            group,
            ["landscapes", "id"],
            "group",
        )
        if ls_to_rasterize:
            validate_inputs(
                ls_to_rasterize,
                self.main.ls.valid_ls_survey,
                "landscape_to_rasterize",
            )
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        if id_to_rasterize:
            validate_inputs(
                id_to_rasterize,
                self.main.data.valid_ids,
                "id_to_rasterize",
            )
        grouped_means = self.gis_means(group, slice_name)
        # determine lists (do not perform heavy IO)
        landscapes = (
            convert_string_to_list(ls_to_rasterize)
            if ls_to_rasterize
            else list(self.main.ls.valid_ls_survey)
        )
        # id handling: None -> treat as empty list (meaning landscape-only)
        id_list = []
        if group == "id":
            try:
                id_list = grouped_means.index.get_level_values("ID").unique().tolist()
            except Exception as e:
                print(f"🛠️ [rasterize]: could not get ID list from grouped means: {e}")
        ids = (
            id_list
            if id_to_rasterize is None
            else convert_string_to_list(id_to_rasterize)
        )

        out = {}
        for landscape in landscapes:
            if ls_to_rasterize and landscape not in ls_to_rasterize:
                continue
            if ids:
                for i in ids:
                    if id_to_rasterize and i not in id_to_rasterize:
                        continue
                    key = f"ID_{i}_{landscape}_{energy}"
                    name = f"raster_id/single_value_raster/{self.main.short}_ID{str(i)}_{energy}_{landscape}"
                    out[key] = make_path(self.main.outpaths, "raster", name, "tif")
            else:
                key = f"{landscape}_{energy}"
                name = f"raster_landscape/{self.main.short}_{energy}_{landscape}_mean"
                out[key] = make_path(self.main.outpaths, "raster", name, "tif")
        return out

    @pipeline_step(
        output=lambda self, **kw: self._rasterize_output(**kw), deps=["ls.create_ls"]
    )
    def rasterize(
        self,
        group: str,
        energy: str,
        ls_to_create: Optional[Union[str, List[str]]] = None,
        id_to_create: Optional[Union[str, List[str]]] = None,
        slice_name: str = "landscapes",
        save: bool = False,
        plotter: bool = False,
    ) -> Dict[str, str]:
        import gc

        # preload AOI once when saving to avoid repeated reads
        aoi = None
        if save:
            try:
                aoi = gpd.read_file(f"{self.main.filepaths['aoi']}")
            except Exception:
                aoi = None

        validate_inputs(
            group,
            ["landscapes", "id"],
            "group",
        )
        if ls_to_create:
            validate_inputs(
                ls_to_create,
                self.main.ls.valid_ls_survey,
                "ls_to_create",
            )
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        if id_to_create:
            validate_inputs(
                id_to_create,
                self.main.data.valid_ids,
                "id_to_create",
            )

        grouped_means = self.gis_means(group, slice_name)

        # build iterables once (keeps original filtering semantics)
        landscapes = (
            convert_string_to_list(ls_to_create)
            if ls_to_create
            else list(self.main.ls.valid_ls_survey)
        )
        id_list = []
        if group == "id":
            try:
                id_list = grouped_means.index.get_level_values("ID").unique().tolist()
            except Exception as e:
                print(f"🛠️ [rasterize]: could not get ID list from grouped means: {e}")
        ids = id_list if id_to_create is None else convert_string_to_list(id_to_create)
        # create results output dict
        results: Dict[str, str] = {}
        try:
            for landscape in landscapes:
                if ls_to_create and landscape not in ls_to_create:
                    continue
                for i in ids or [None]:
                    if id_to_create and i not in id_to_create:
                        continue
                    idx = (i, landscape, energy) if i else (landscape, energy)
                    try:
                        mean_val = grouped_means.xs(idx).iloc[0]
                    except Exception:
                        print(f"🛠️ [rasterize]: no grouped mean for {idx}, skipping")
                        continue
                    print(
                        f"🛠️ [rasterize]: creating raster for {landscape} {energy} ID {i}..."
                    )

                    if i is not None:
                        raster_name = f"raster_id/single_value_raster/{self.main.short}_ID{str(i)}_{energy}_{landscape}"
                        plot_title = f"Mean value for {landscape} and {energy} and ID{i} in {self.main.short}"
                    else:
                        raster_name = f"raster_landscape/{self.main.short}_{energy}_{landscape}_mean"
                        plot_title = f"Mean value for {landscape} and {energy} in {self.main.short}"

                    save_fn_raster = make_path(
                        self.main.outpaths,
                        "raster",
                        raster_name,
                        "tif",
                    )
                    ls_path = f"{self.main.outpaths['ls']}{landscape}.shp"
                    gdf = gpd.read_file(ls_path)
                    try:
                        if landscape == "TIF":
                            gdf = gdf[
                                ~gdf["AREA_CODE"].isin([2510, 2511, 2512, 2513, 2519])
                            ]
                        if gdf.crs != self.main.crs:
                            gdf = gdf.to_crs(self.main.crs)

                        # ensure val_mean column exists and is numeric
                        if "val_mean" not in gdf.columns:  # check if field exists
                            gdf["val_mean"] = np.nan
                        # initialize field, float, two decimals
                        gdf["val_mean"] = gdf["val_mean"].astype("float64").round(2)

                        gdf["val_mean"] = mean_val

                        raster = None
                        if save:
                            raster = create_raster(
                                gdf, "val_mean", save_fn_raster, aoi, 100, self.main.crs  # type: ignore
                            )
                        if plotter and raster is not None:
                            quick_plot("raster", raster, plot_title)
                    finally:
                        # free memory of large objects immediately
                        try:
                            del gdf, raster
                        except Exception as e:
                            pass
                        try:
                            # if create_raster returned a dataset-like object, try to close it
                            if "raster" in locals() and hasattr(raster, "close"):
                                raster.close()  # type: ignore
                        except Exception:
                            pass
                        try:
                            del raster
                        except Exception:
                            pass
                        # collect garbage to release memory / file handles promptly
                        gc.collect()
                    if i is not None:
                        key = f"ID_{i}_{landscape}_{energy}"
                        results[key] = save_fn_raster
                    else:
                        key = f"{landscape}_{energy}"
                        results[key] = save_fn_raster
        finally:
            # ensure AOI freed from memory
            try:
                del aoi
            except Exception:
                pass
            gc.collect()

        return results

    def _raster_mean_output(self, group, energy, id_to_create=None, **kwargs):
        """
        Lightweight: return expected dict of raster mean file paths without reading files.
        Uses same naming convention as raster_mean.
        """
        validate_inputs(
            group,
            ["landscapes", "id"],
            "group",
        )
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        if id_to_create:
            validate_inputs(
                id_to_create,
                self.main.data.valid_ids,
                "id_to_create",
            )
        results = {}
        if group == "landscapes":
            name = f"raster_final/{self.main.short}_landscapes_{energy}_mean"
            results[energy] = make_path(self.main.outpaths, "raster", name, "tif")
        if group == "id":
            id_list = [
                str(k)
                for k in self.main.data.df_survey.index.get_level_values("ID")
                .unique()
                .tolist()
            ]
            ids = (
                id_list
                if id_to_create is None
                else convert_string_to_list(id_to_create)
            )
            for i in ids:
                if id_to_create and i not in id_to_create:
                    continue
                name = f"raster_id/{self.main.short}_ID{i}_{energy}_mean"
                results[f"ID_{i}_{energy}"] = make_path(
                    self.main.outpaths, "raster", name, "tif"
                )
        return results

    @pipeline_step(
        output=lambda self, **kw: self._raster_mean_output(**kw),
        deps=["rasterize"],
    )
    def raster_mean(
        self,
        group: str,
        energy: str,
        id_to_create: Optional[Union[str, List[str]]] = None,
        save: bool = False,
        plotter: bool = False,
    ) -> Dict[str, np.ndarray]:
        validate_inputs(
            group,
            ["landscapes", "id"],
            "group",
        )
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        if id_to_create:
            validate_inputs(
                id_to_create,
                self.main.data.valid_ids,
                "id_to_create",
            )

        results = {}

        if group == "landscapes":
            print(f"🛠️ [raster_mean]: creating raster mean for landscapes {energy}...")
            raster_dir = f"{self.main.outpaths['raster']}raster_landscape/*.tif"
            raster_pathlist = [p for p in glob.glob(raster_dir) if energy in p]

            rasters = [rio.open(path).read(1) for path in raster_pathlist]
            out_mean = np.nanmean(rasters, axis=0)

            with rio.open(raster_pathlist[0]) as src:
                meta = src.meta.copy()

            plot_title = f"Suitability map for {energy} in {self.main.short}"

            if plotter:
                quick_plot("raster", out_mean, plot_title, cmap_raster)

            save_fn = make_path(
                self.main.outpaths,
                "raster",
                f"raster_final/{self.main.short}_landscapes_{energy}_mean",
                "tif",
            )
            if save:
                with rio.open(save_fn, "w+", **meta) as dst:
                    dst.write(out_mean.astype(rio.float32), 1)
            results[energy] = save_fn

        elif group == "id":
            print(f"🛠️ [raster_mean]: creating raster mean for IDs {energy}...")
            raster_dir = (
                f"{self.main.outpaths['raster']}raster_id/single_value_raster/*.tif"
            )
            raster_pathlist = glob.glob(raster_dir)
            id_list = [
                str(k)
                for k in self.main.data.df_survey.index.get_level_values("ID")
                .unique()
                .tolist()
            ]
            ids = (
                id_list
                if id_to_create is None
                else convert_string_to_list(id_to_create)
            )

            for i in ids:
                if id_to_create and i not in id_to_create:
                    continue
                print(
                    f"🛠️ [raster_mean]: creating raster mean for ID {i} and {energy}..."
                )
                paths_list = [
                    k for k in raster_pathlist if energy in k and f"_ID{i}_" in k
                ]

                rasters = [rio.open(path).read(1) for path in paths_list]
                out_mean = np.nanmean(rasters, axis=0)

                with rio.open(paths_list[0]) as src:
                    meta = src.meta.copy()
                plot_title = (
                    f"Suitability map for ID{i} and {energy} in {self.main.short}"
                )
                if plotter:
                    quick_plot("raster", out_mean, plot_title, cmap_raster)

                save_fn = make_path(
                    self.main.outpaths,
                    "raster",
                    f"raster_id/{self.main.short}_ID{i}_{energy}_mean",
                    "tif",
                )
                if save:
                    with rio.open(save_fn, "w+", **meta) as dst:
                        dst.write(out_mean.astype(rio.float32), 1)
                results[f"ID_{i}_{energy}"] = save_fn

        return results

    def _raster_mean_subset_by_id_output(
        self,
        energy: str,
        data: str,
        column: Optional[str] = None,
        linkage: Optional[str] = "ward",
        subset_to_create: Optional[List[str]] = None,
        slice_name: str = "landscapes",
        **kwargs,
    ) -> Dict[str, str]:
        """
        Lightweight: return expected output dict for raster_mean_subset_by_id without reading files.
        Mirrors the same keys and path-format used by raster_mean_subset_by_id.
        """
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        validate_inputs(
            data,
            ["cluster", "columns"],
            "data",
        )

        # If user requested "columns" mode, column must be provided (can't be None)
        if data == "columns" and column is None:
            raise ValueError(
                "Parameter 'column' is required when data == 'columns'. "
                "Provide e.g. column='field' or column='category'."
            )
        if data == "columns":
            validate_inputs(
                column,
                ["field", "category", None],
                "column",
            )

        if data == "cluster":
            cluster_map = self.main.cluster.get_cluster_ids(slice_name, linkage)  # type: ignore
            subsets = list(cluster_map.keys())
        else:
            col_map = self.main.data.subset_id(column)  # type: ignore
            subsets = list(col_map.keys())

        # restrict to requested subsets if provided
        if subset_to_create:
            validate_inputs(
                subset_to_create,
                subsets,
                "subset_to_create",
            )

        results: Dict[str, str] = {}
        for subset in subsets:
            if subset_to_create and subset not in subset_to_create:
                continue
            save_fn = make_path(
                self.main.outpaths,
                "raster",
                f"raster_subset/{data}/{column if data=='columns' else ''}/{self.main.short}_subset_{data}_{subset}_{energy}_mean",
                "tif",
            )
            results[f"{data}_{subset}_{energy}"] = save_fn

        return results

    @pipeline_step(
        output=lambda self, **kw: self._raster_mean_subset_by_id_output(**kw),
        deps=[
            {
                "name": "raster_mean",
                "args": {"group": "id"},
            },
        ],
    )
    def raster_mean_subset_by_id(
        self,
        energy: str,
        data: str,
        column: Optional[str] = None,
        linkage: Optional[str] = "ward",
        subset_to_create: Optional[List[str]] = None,
        slice_name: str = "landscapes",
        save: bool = False,
        plotter: bool = False,
    ) -> Dict[str, str]:
        """
        Compute and optionally save the mean suitability raster for each subset (cluster or user-defined column group)
        by averaging per-ID raster files.

        Parameters
        ----------
        energy : str
            Energy identifier used in raster filenames and titles (e.g., "wind", "pv").
        data : str
            Either "cluster" or "columns". Determines how subsets and ID lists are obtained.
        column : Optional[str], optional
            When data == "columns", the column name or identifier used to obtain subset groups via
            self.main.data.subset_id(column). Ignored when data == "cluster". Default is None.
        linkage : Optional[str], optional
            Linkage method forwarded to cluster lookup when data == "cluster". Default is "ward".
        subset_to_create : Optional[List[str]], optional
            If provided, restrict processing to this subset list. Validated against discovered subset keys.
            Default is None.
        slice_name : str, optional
            Slice identifier forwarded to cluster lookup when data == "cluster". Default is "landscapes".
        save : bool, optional
            If True, write the computed mean raster to disk. Default is False.
        plotter : bool, optional
            If True, call quick_plot to display each computed or loaded mean raster. Default is False.

        Returns
        -------
        None

        Examples
        --------
        Call for cluster means:
            self.raster_mean_subset_by_id(energy="pv", data="cluster", linkage="ward", plotter=True)

        Call for column-group means and save outputs:
            self.raster_mean_subset_by_id(energy="wind", data="columns", column="field", save=True)
        """
        validate_inputs(
            energy,
            self.main.energy,
            "energy",
        )
        validate_inputs(
            data,
            ["cluster", "columns"],
            "data",
        )
        if data == "columns" and column is None:
            raise ValueError(
                "Parameter 'column' is required when data == 'columns'. "
                "Provide e.g. column='field' or column='category'."
            )
        if data == "columns":
            validate_inputs(
                column,
                ["field", "category", None],
                "column",
            )

        if data == "cluster":
            subsets = [*self.main.cluster.get_cluster_ids(slice_name, linkage).keys()]  # type: ignore
            id_lists = [
                *self.main.cluster.get_cluster_ids(slice_name, linkage).values()  # type: ignore
            ]

        if data == "columns":
            subsets = [*self.main.data.subset_id(column).keys()]  # type: ignore
            id_lists = [*self.main.data.subset_id(column).values()]  # type: ignore

        validate_inputs(
            subset_to_create,
            subsets,
            "subset_to_create",
        )

        raster_dir = f"{self.main.outpaths['raster']}raster_id/*.tif"
        raster_pathlist = glob.glob(raster_dir)
        results = {}
        # process each subset
        for subset in subsets:
            if subset_to_create and subset not in subset_to_create:
                continue
            print(
                f"🛠️ [raster_mean_subset_by_id]: processing subset {subset} for {energy}..."
            )
            # collect all paths for this subset and energy across its IDs
            ids_for_subset = id_lists[subsets.index(subset)]
            paths_list = [
                k
                for k in raster_pathlist
                for i in ids_for_subset
                if energy in k and f"_ID{i}_" in k
            ]

            save_fn = make_path(
                self.main.outpaths,
                "raster",
                f"raster_subset/{data}/{column if data=='columns' else ''}/{self.main.short}_subset_{data}_{subset}_{energy}_mean",
                "tif",
            )
            rasters = [rio.open(path).read(1) for path in paths_list if energy in path]

            out_mean = np.nanmean(rasters, axis=0)

            with rio.open(paths_list[0]) as src:
                meta = src.meta.copy()
            if plotter:
                if data == "cluster":
                    plot_title = f"Suitability map for Cluster {int(subset)+1} and {energy} in {self.main.short}"
                if data == "columns":
                    plot_title = f"Suitability map for group {subset} and {energy} in {self.main.short}"
                quick_plot("raster", out_mean, plot_title, cmap_raster)
            if save:
                with rio.open(save_fn, "w+", **meta) as dst:
                    dst.write(out_mean.astype(rio.float32), 1)
            results[f"{data}_{subset}_{energy}"] = save_fn

        return results
