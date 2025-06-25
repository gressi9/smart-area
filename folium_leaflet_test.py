import folium
import geopandas as gpd

lat, lon = 51.7563108, 14.3328679

gdf = gpd.read_file(
    "X:/SmartArea/python/gis_export/lauspree/restrictions/shapes/lauspree_wind_free_overlay.shp"
)

gdf1 = gpd.read_file(
    "X:/SmartArea/python/gis_export/lauspree/restrictions/shapes/lauspree_wind_res_overlay.shp"
)
gdf2 = gpd.read_file(
    "X:/SmartArea/python/gis_export/lauspree/restrictions/shapes/lauspree_wind_exc_overlay.shp"
)


# reproject to WGS84
gdf = gdf.to_crs(epsg=4326)
gdf1 = gdf1.to_crs(epsg=4326)
gdf2 = gdf2.to_crs(epsg=4326)

# Interactive map
m = folium.Map(
    location=[lat, lon],
    zoom_start=10,
    tiles="OpenStreetMap",
    control_scale=True,
)

folium.Marker(
    location=[lat, lon], popup="Cottbus", icon=folium.Icon(icon="cloud", color="red")
).add_to(m)

folium.GeoJson(
    gdf,
    name="wind_free",
    tooltip="free of restriction",
    style_function=lambda x: {
        "fillColor": "green",
        "color": "black",
        "weight": 0,
        "fillOpacity": 0.69,
    },
    control=True,
).add_to(m)

folium.GeoJson(
    gdf1,
    name="wind_res",
    tooltip="restricted",
    style_function=lambda x: {
        "fillColor": "orange",
        "color": "black",
        "weight": 0,
        "fillOpacity": 0.69,
    },
    control=True,
).add_to(m)

folium.GeoJson(
    gdf2,
    name="wind_exc",
    tooltip="excluded",
    style_function=lambda x: {
        "fillColor": "red",
        "color": "black",
        "weight": 0,
        "fillOpacity": 0.69,
    },
    control=True,
).add_to(m)

folium.LayerControl().add_to(m)

m.save("X:/SmartArea/python/folium_export/lauspree_restrictions_map_TEST.html")

m
