import os
import time
from matplotlib import pyplot as plt
import seaborn as sns
import geopandas as gpd
from typing import Any, Dict, Literal

sns.set_theme(font_scale=1.5, style="white")

from class_maps import Maps


class Maps_restriction(Maps):

    def __init__(
        self,
        filepaths: Dict[str, str],
        region: str,
        short: str,
        crs: str,
        crs_name: str,
        outpaths: Dict[str, str],
        slices=None,
    ):
        super().__init__(filepaths, region, short, crs, crs_name, outpaths, slices=None)

        self.area_codes = self.get_area_codes_restriction()
        self.key_list_restrictions = [*self.area_codes[self.energy[0]].keys()]

    def validate_inputs(self, energy: str = None, restriction: str = None):
        if energy and energy not in self.energy:
            raise ValueError(
                f"Invalid value for energy: {energy}.\n\nExpected one of {self.energy}"
            )
        if restriction and restriction not in self.key_list_restrictions:
            raise ValueError(
                f"Invalid value for restriction: {restriction}.\n\nExpected one of {self.key_list_restrictions}"
            )

    def read_shape_lq(self) -> Any:
        return gpd.read_file(f"{self.outpaths['full']}LQ.shp")

    def select_restrictions_shape(self, energy: str, restriction: str):
        self.validate_inputs(energy=energy, restriction=restriction)

        restriction_ac_list = self.area_codes[energy][restriction]
        shp_lq = self.read_shape_lq()
        selected_shp = shp_lq[shp_lq["AREA_CODE"].isin(restriction_ac_list)]

        return selected_shp

    def dissolve_shp(
        self,
        energy: str,
        restriction: str,
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
    ):
        self.validate_inputs(energy=energy, restriction=restriction)
        save_fn = f"{self.outpaths['shapes_restriction']}{self.short}_{energy}_{restriction}.shp"
        plot_title = f"Dissolved shape for {energy} {restriction} in {self.region}"
        if not self.overwrite_check(save_fn, silent, overwrite):
            shp = gpd.read_file(save_fn)
            if plotter:
                self.quick_plot("shape", shp, plot_title)
            return shp

        # actually creating file from here
        start_time = time.perf_counter()
        shp = self.select_restrictions_shape(energy, restriction)
        if shp.empty:
            print(f"No data found for the given restriction: {restriction}.")
            return None
        shp_dissolved = shp.dissolve()
        if plotter:
            self.quick_plot(
                "shape",
                shp_dissolved,
                f"Dissolved shape for {energy} {restriction} in {self.region}",
            )
        if save:
            self.check_existing_directory(save_fn)
            shp_dissolved[["geometry"]].to_file(
                save_fn, driver="ESRI Shapefile", mode="w"
            )
        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return shp_dissolved[["geometry"]]

    def overlay_shapes_restriction(
        self,
        energy: str,
        restriction: str,
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
    ):
        self.validate_inputs(energy=energy, restriction=restriction)
        save_fn = f"{self.outpaths['shapes_restriction']}{self.short}_{energy}_{restriction}_overlay.shp"
        plot_title = f"Overlayed shape for {energy} {restriction} in {self.region}"
        if not self.overwrite_check(save_fn, silent, overwrite):
            shp = gpd.read_file(save_fn)
            if plotter:
                self.quick_plot("shape", shp, plot_title)
            return shp

        # actually creating file from here
        start_time = time.perf_counter()
        # load shapefiles for overlay operations
        shp_exc = self.dissolve_shp(
            energy, "exc", save=True, plotter=False, silent=True, overwrite=overwrite
        )
        shp_res = self.dissolve_shp(
            energy, "res", save=True, plotter=False, silent=True, overwrite=overwrite
        )
        shp_free = self.dissolve_shp(
            energy, "free", save=True, plotter=False, silent=True, overwrite=overwrite
        )
        exc = gpd.read_file(f"{self.filepaths['exc']}").dissolve()[["geometry"]]

        layers_dict = {
            "exc": [shp_exc, exc],
            "res": [shp_res, shp_exc, exc],
            "free": [shp_free, shp_exc, shp_res, exc],
        }
        # overlay shapefiles
        overlay = layers_dict[restriction][0]
        for layer in layers_dict[restriction][1:]:
            overlay = overlay.overlay(layer, how="difference")
        if plotter:
            self.quick_plot("shape", overlay, plot_title)
        if save:
            self.check_existing_directory(save_fn)
            overlay.to_file(save_fn, driver="ESRI Shapefile", mode="w")
        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return overlay

    def merge_full_restriction_map(
        self,
        energy: str,
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
    ):
        self.validate_inputs(energy=energy)
        save_fn = f"{self.outpaths['shapes_restriction']}{self.short}_{energy}_restriction_map.shp"
        self.check_existing_directory(save_fn)
        plot_title = f"Restriction map for {energy} in {self.region}"
        if not self.overwrite_check(save_fn, silent, overwrite):
            shp = gpd.read_file(save_fn)
            if plotter:
                self.quick_plot("shape", shp, plot_title, color_shape=True, exc=True)
            return shp

        # actually creating file from here
        start_time = time.perf_counter()
        restrictions = {
            "exc": "excluded",
            "res": "restricted",
            "free": "potentially free",
        }
        shp_list = []
        for restriction, status in restrictions.items():
            shp = self.overlay_shapes_restriction(
                energy,
                restriction=restriction,
                save=True,
                plotter=False,
                silent=True,
                overwrite=overwrite,
            )
            shp["status"] = status
            shp_list.append(shp)
        shp_restrictions_merged = gpd.pd.concat(shp_list)
        if plotter:
            self.quick_plot(
                "shape", shp_restrictions_merged, plot_title, color_shape=True, exc=True
            )
        if save:
            shp_restrictions_merged.to_file(save_fn, driver="ESRI Shapefile", mode="w")
        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return shp_restrictions_merged

    def create_pv_centroids(
        self,
        energy: Literal["pv"] = "pv",
        restriction: Literal["free"] = "free",
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
    ):
        # error handling
        if energy != "pv":
            raise ValueError(f"Invalid value for energy: {energy}.\n\nExpected 'pv'")
        if restriction != "free":
            raise ValueError(
                f"Invalid value for restriction: {restriction}.\n\nExpected 'free'"
            )
        save_fn_centroid = f"{self.outpaths['shapes_restriction']}{self.short}_{energy}_{restriction}_centroid.shp"
        save_fn_filtered = f"{self.outpaths['shapes_restriction']}{self.short}_{energy}_{restriction}_filtered_centroids.shp"
        self.check_existing_directory(save_fn_filtered)

        if not self.overwrite_check(save_fn_filtered, silent, overwrite):
            centroids = gpd.read_file(save_fn_centroid)
            filtered = gpd.read_file(save_fn_filtered)
            if plotter:
                self.quick_plot("shape", centroids, f"{energy} {restriction} centroids")
                self.quick_plot("shape", filtered, f"{energy} {restriction} filtered")
            return centroids, filtered

        # actually creating file from here
        start_time = time.perf_counter()
        # load shapefile
        shp = self.overlay_shapes_restriction(
            energy=energy,
            restriction=restriction,
            save=True,
            plotter=False,
            silent=True,
            overwrite=overwrite,
        )
        # explode shapefile to get unique polygons again
        shp_exploded = shp.explode(index_parts=False).reset_index(drop=True)
        shp_exploded["area"] = shp_exploded.geometry.area

        # filter the polygons for area greater than 1ha (minimum size for one pv plant)
        shp_filtered = shp_exploded[shp_exploded["area"] > 10000].copy()
        shp_filtered["centroid"] = (
            shp_filtered.geometry.representative_point()
        )  # representative_point(): Always finds a point that lies within the polygon’s actual boundaries, avoiding holes.
        shp_filtered["lon_centroid"] = shp_filtered["centroid"].x
        shp_filtered["lat_centroid"] = shp_filtered["centroid"].y

        centroids_gdf = shp_filtered[["centroid"]].set_geometry("centroid")

        if plotter:
            self.quick_plot("shape", centroids_gdf, f"{energy} {restriction} centroids")
            self.quick_plot("shape", shp_filtered, f"{energy} {restriction} filtered")
        if save:
            shp_filtered = shp_filtered.drop(columns=["centroid"])
            centroids_gdf.to_file(save_fn_centroid, driver="ESRI Shapefile", mode="w")
            shp_filtered.to_file(save_fn_filtered, driver="ESRI Shapefile", mode="w")
        print(
            f"Done! Created file {save_fn_filtered.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return centroids_gdf, shp_filtered


filepaths_lauspree = {
    "lq_table": "X:/SmartArea/Tabellen/LQ_lauspree.xlsx",
    "shapes": "X:/SmartArea/Shapes/lauspree/*.shp",
    "csv": "X:/SmartArea/Tabellen/lauspree_complete.csv",
    "aoi": "X:/SmartArea/python/gis_source/lauspree/aoi.shp",
    "aoi_county": "X:/SmartArea/python/gis_source/lauspree/aoi_county.shp",
    "exc": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_lq/EXC.shp",
    "wind_zones": "X:/SmartArea/python/gis_source/lauspree/wind_suitability_zone.shp",
    "wea": "X:/SmartArea/python/gis_source/lauspree/wea.shp",
    "cities": "X:/SmartArea/python/gis_source/lauspree/cities.shp",
    "raster_wind": "X:/SmartArea/python/gis_export/lauspree/survey/raster/raster_final/lauspree_landscapes_wind_mean.tif",
    "raster_pv": "X:/SmartArea/python/gis_export/lauspree/survey/raster/raster_final/lauspree_landscapes_pv_mean.tif",
}
outpaths_lauspree = {
    "lq": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_lq/",
    "ls": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_ls/",
    "full": "X:/SmartArea/python/gis_export/lauspree/lq/",
    "excel": "X:/SmartArea/python/data_export/excel/",
    "shape": "X:/SmartArea/python/gis_export/lauspree/survey/shapes/",
    "raster": "X:/SmartArea/python/gis_export/lauspree/survey/raster/",
    "plots": "X:/SmartArea/python/plots/lauspree/",
    "shapes_restriction": "X:/SmartArea/python/gis_export/lauspree/restrictions/shapes/",
}
lauspree = Maps_restriction(
    filepaths=filepaths_lauspree,
    region="Lausitz-Spreewald",
    short="lauspree",
    crs="epsg:25833",
    crs_name="ETRS 1989 UTM Zone 33N",
    outpaths=outpaths_lauspree,
)

filepaths_ingo = {
    "lq_table": "X:/SmartArea/Tabellen/LQ_ingo.xlsx",
    "shapes": "X:/SmartArea/Shapes/ingo/*.shp",
    "csv": "X:/SmartArea/Tabellen/ingo_complete.csv",
    "aoi": "X:/SmartArea/python/gis_source/ingo/aoi.shp",
    "aoi_county": "X:/SmartArea/python/gis_source/ingo/aoi_county.shp",
    "exc": "X:/SmartArea/python/gis_export/ingo/lq/shapes_lq/EXC.shp",
    "wind_zones": "",  # no designated wind areas in Ingolstadt
    "wea": "X:/SmartArea/python/gis_source/ingo/wea.shp",
    "cities": "X:/SmartArea/python/gis_source/ingo/cities.shp",
    "raster_wind": "X:/SmartArea/python/gis_export/ingo/survey/raster/raster_final/ingo_landscapes_wind_mean.tif",
    "raster_pv": "X:/SmartArea/python/gis_export/ingo/survey/raster/raster_final/ingo_landscapes_pv_mean.tif",
}
outpaths_ingo = {
    "lq": "X:/SmartArea/python/gis_export/ingo/lq/shapes_lq/",
    "ls": "X:/SmartArea/python/gis_export/ingo/lq/shapes_ls/",
    "full": "X:/SmartArea/python/gis_export/ingo/lq/",
    "excel": "X:/SmartArea/python/data_export/excel/",
    "shape": "X:/SmartArea/python/gis_export/ingo/survey/shapes/",
    "raster": "X:/SmartArea/python/gis_export/ingo/survey/raster/",
    "plots": "X:/SmartArea/python/plots/ingo/",
    "shapes_restriction": "X:/SmartArea/python/gis_export/ingo/restrictions/shapes/",
}
ingo = Maps_restriction(
    filepaths=filepaths_ingo,
    region="Ingolstadt",
    short="ingo",
    crs="epsg:25832",
    crs_name="ETRS 1989 UTM Zone 32N",
    outpaths=outpaths_ingo,
)

ingo.dissolve_shp(energy="wind", restriction="res")
# ingo.create_full_restriction_map('wind')
# ingo.overlay_shapes_restriction(energy='pv', restriction='free', save=True, silent=True)
# ingo.merge_full_restriction_map(energy='wind', save=True)

lauspree.dissolve_shp(energy="wind", restriction="res")
