# modules/raster.py

from pathlib import Path
import numpy as np
import pandas as pd
import rasterio as rio
import geopandas as gpd

from typing import Dict, List, TYPE_CHECKING, Optional, Union

if TYPE_CHECKING:
    from main import Main

# import custom utility functions
from pipeline import pipeline_step
from core.utils import (
    convert_string_to_list,
    create_raster,
    quick_plot,
    validate_inputs,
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
        """Calculate mean suitability scores grouped by landscape service and energy type.

        Processes survey data by melting it, remapping landscape columns to GIS short names,
        and computing grouped means. Results can be aggregated at the landscape level or
        per individual respondent (ID), depending on the grouping parameter.

        Parameters
        ----------
        group : str
            Grouping level - either "landscapes" (aggregate across all respondents) or "id"
            (compute means per individual respondent)
        slice_name : str, optional
            Data slice to process, typically "landscapes" for landscape service ratings,
            by default "landscapes"
        save : bool, optional
            Whether to save the results to an Excel file, by default False
        printer : bool, optional
            Whether to print the results to console, by default False

        Returns
        -------
        pd.DataFrame
            DataFrame with mean suitability scores grouped by landscape service and energy type,
            optionally including ID level if group="id"
        """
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

        save_fn = self.main.paths.gis_means_out(group)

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
        """Return output file paths for raster files without performing I/O operations.

        Lightweight helper method that determines the expected output file paths for raster
        files. Used by the pipeline system to resolve dependencies and validate outputs
        without reading or creating actual files.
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
                    out[key] = self.main.paths.raster_id_single_value_out(
                        energy=energy,
                        landscape=landscape,
                        id_nr=str(i),
                    )
            else:
                key = f"{landscape}_{energy}"
                out[key] = self.main.paths.raster_landscape_mean_out(energy, landscape)
        return out

    @pipeline_step(
        output=lambda self, **kw: self._rasterize_output(**kw),
        deps=["ls.create_ls"],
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
    ) -> Dict[str, Path]:
        """Create raster files from landscape shapefiles with mean suitability values.

        Converts vector landscape shapefiles to raster format by assigning mean suitability
        scores (computed from survey data) to each landscape polygon. Can create rasters at
        the landscape aggregate level or per individual respondent (ID). Each landscape service
        is rasterized separately with its corresponding mean value for the specified energy type.

        Parameters
        ----------
        group : str
            Grouping level - either "landscapes" (aggregate across all respondents) or "id"
            (create separate rasters for each individual respondent)
        energy : str
            Energy type, either "wind" or "pv"
        ls_to_create : Optional[Union[str, List[str]]], optional
            Specific landscape service(s) to rasterize - can be a single landscape name or list
            of names. If None, processes all valid landscape services, by default None
        id_to_create : Optional[Union[str, List[str]]], optional
            Specific respondent ID(s) to process when group="id" - can be a single ID or list
            of IDs. If None, processes all respondent IDs, by default None
        slice_name : str, optional
            Data slice to process, typically "landscapes" for landscape service ratings,
            by default "landscapes"
        save : bool, optional
            Whether to save the raster files to disk, by default False
        plotter : bool, optional
            Whether to display plots of the created rasters, by default False

        Returns
        -------
        Dict[str, Path]
            Dictionary mapping raster identifiers (landscape_energy or ID_id_landscape_energy)
            to their output file paths
        """
        import gc

        # preload AOI once when saving to avoid repeated reads
        aoi = None
        if save:
            try:
                aoi = gpd.read_file(self.main.paths._aoi)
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
        results: Dict[str, Path] = {}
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
                        save_fn_raster = self.main.paths.raster_id_single_value_out(
                            energy=energy,
                            landscape=landscape,
                            id_nr=str(i),
                        )
                        plot_title = f"Mean value for {landscape} and {energy} and ID{i} in {self.main.short}"
                    else:
                        save_fn_raster = self.main.paths.raster_landscape_mean_out(
                            energy, landscape
                        )
                        plot_title = f"Mean value for {landscape} and {energy} in {self.main.short}"

                    ls_path = self.main.paths.ls_out(landscape)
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

    def _raster_mean_output(
        self,
        group,
        energy,
        id_to_create=None,
        **kwargs,
    ) -> Dict[str, Path]:
        """Return output file paths for raster files without performing I/O operations.

        Lightweight helper method that determines the expected output file paths for raster
        files. Used by the pipeline system to resolve dependencies and validate outputs
        without reading or creating actual files.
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
            results[energy] = self.main.paths.raster_mean_out(energy)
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
                results[f"ID_{i}_{energy}"] = self.main.paths.raster_mean_id_out(
                    energy, i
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
        """Compute mean suitability rasters by averaging across all landscape services.

        Aggregates individual landscape service rasters into composite mean suitability maps
        for the specified energy type. When group="landscapes", creates a single mean raster
        averaging all landscape services across all respondents. When group="id", creates
        separate mean rasters for each individual respondent by averaging their landscape
        service ratings.

        Parameters
        ----------
        group : str
            Grouping level - either "landscapes" (single aggregate mean across all respondents)
            or "id" (separate means per individual respondent)
        energy : str
            Energy type, either "wind" or "pv"
        id_to_create : Optional[Union[str, List[str]]], optional
            Specific respondent ID(s) to process when group="id" - can be a single ID or list
            of IDs. If None, processes all respondent IDs. Ignored when group="landscapes",
            by default None
        save : bool, optional
            Whether to save the mean raster files to disk, by default False
        plotter : bool, optional
            Whether to display plots of the computed mean rasters, by default False

        Returns
        -------
        Dict[str, np.ndarray]
            Dictionary mapping identifiers (energy type or ID_id_energy) to output file paths
            for the computed mean rasters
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
            print(f"🛠️ [raster_mean]: creating raster mean for landscapes {energy}...")
            raster_pathlist = [
                p
                for p in self.main.paths._raster_landscape_dir.glob("*.tif")
                if energy in p.name
            ]

            rasters = [rio.open(path).read(1) for path in raster_pathlist]
            out_mean = np.nanmean(rasters, axis=0)

            with rio.open(raster_pathlist[0]) as src:
                meta = src.meta.copy()

            plot_title = f"Suitability map for {energy} in {self.main.short}"

            if plotter:
                quick_plot("raster", out_mean, plot_title, cmap_raster)

            save_fn = self.main.paths.raster_mean_out(energy)
            if save:
                with rio.open(save_fn, "w+", **meta) as dst:
                    dst.write(out_mean.astype(rio.float32), 1)
            results[energy] = save_fn

        elif group == "id":
            print(f"🛠️ [raster_mean]: creating raster mean for IDs {energy}...")
            raster_pathlist = list(self.main.paths._raster_single_id_dir.glob("*.tif"))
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
                    k
                    for k in raster_pathlist
                    if energy in k.name and f"_ID{i}_" in k.name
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

                save_fn = self.main.paths.raster_mean_id_out(energy, i)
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
    ) -> Dict[str, Path]:
        """Return output file paths for raster files without performing I/O operations.

        Lightweight helper method that determines the expected output file paths for raster
        files. Used by the pipeline system to resolve dependencies and validate outputs
        without reading or creating actual files.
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

        results = {}
        for subset in subsets:
            if subset_to_create and subset not in subset_to_create:
                continue
            save_fn = self.main.paths.raster_mean_subset_out(
                energy,
                subset,
                data,
                column,  # type: ignore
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
    ) -> Dict[str, Path]:
        """Compute mean suitability rasters for respondent subsets grouped by clustering or attributes.

        Creates aggregate mean rasters for groups of respondents by averaging their individual
        per-ID rasters. Subsets can be defined either through hierarchical clustering analysis
        (data="cluster") or by grouping respondents based on attribute columns like field of work
        or demographic category (data="columns"). This enables comparison of spatial suitability
        patterns across different respondent groups.

        Parameters
        ----------
        energy : str
            Energy type, either "wind" or "pv"
        data : str
            Subset definition method - either "cluster" (use clustering results to group IDs)
            or "columns" (group IDs by values in an attribute column)
        column : Optional[str], optional
            Column name for grouping when data="columns" - either "field" (field of work) or
            "category" (demographic category). Required when data="columns", ignored when
            data="cluster", by default None
        linkage : Optional[str], optional
            Hierarchical clustering linkage method when data="cluster" (e.g., "ward", "complete",
            "average"). Ignored when data="columns", by default "ward"
        subset_to_create : Optional[List[str]], optional
            Specific subset(s) to process - can be a single subset identifier or list. If None,
            processes all discovered subsets, by default None
        slice_name : str, optional
            Data slice identifier for clustering lookup when data="cluster", typically "landscapes",
            by default "landscapes"
        save : bool, optional
            Whether to save the computed subset mean rasters to disk, by default False
        plotter : bool, optional
            Whether to display plots of the subset mean rasters, by default False

        Returns
        -------
        Dict[str, Path]
            Dictionary mapping subset identifiers (data_subset_energy) to their output raster paths

        Raises
        ------
        ValueError
            If data="columns" but column parameter is None (column is required for column-based grouping)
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
                ["field", "category"],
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

        raster_pathlist = list(self.main.paths._raster_id_dir.glob("*.tif"))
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
                if energy in k.name and f"_ID{i}_" in k.name
            ]

            save_fn = self.main.paths.raster_mean_subset_out(
                energy,
                subset,
                data,
                column,
            )
            rasters = [
                rio.open(path).read(1) for path in paths_list if energy in path.name
            ]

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
