import geopandas as gpd  # type: ignore
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import matplotlib.ticker as mticker
import matplotlib.patches as mpatches
import matplotlib.image as img
from mpl_toolkits.axes_grid1.inset_locator import inset_axes  # type: ignore
from matplotlib_scalebar.scalebar import ScaleBar  # type: ignore
from geopy.distance import geodesic  # type: ignore
import matplotlib.patheffects as path_effects
from matplotlib.lines import Line2D  # Import Line2D for custom legend symbols

# paths to shapefiles
germany_shp = "X:/SmartArea/python/gis_source/ger.shp"
lauspree_shp = "X:/SmartArea/python/gis_source/lauspree/aoi.shp"
fp_cities_lauspree = "X:/SmartArea/python/gis_source/lauspree/cities_berlin.shp"
fp_counties_lauspree = "X:/SmartArea/python/gis_source/lauspree/aoi_county.shp"
fp_biosres_lauspree = "X:/SmartArea/python/gis_source/lauspree/biosres_spreewald.shp"
ingo_shp = "X:/SmartArea/python/gis_source/ingo/aoi.shp"
fp_cities_ingo = "X:/SmartArea/python/gis_source/ingo/cities.shp"
fp_counties_ingo = "X:/SmartArea/python/gis_source/ingo/aoi_county.shp"
lc_shp = "C:/GIS/CLC_landcover/U2018_CLC2018_V2020_20u1.shp"

fontsize_cities = 10  # control fontsize for cities
ms_cities = 10  # control markersize for cities
ls_counties = (0, (1, 2))  # control linestyle for county boundaries
box_aspect = 1.25  # Adjust box aspect for consistent map sizes
lw_regions = 2
lw_counties = 1
lw_ger = 0.75


def degree_formatter(x, pos):
    if x >= 0:
        return f"{x:.2f}°E"
    else:
        return f"{-x:.2f}°W"


def degree_formatter_lat(y, pos):
    if y >= 0:
        return f"{y:.2f}°N"
    else:
        return f"{-y:.2f}°S"


def compute_dx_for_latitude(latitude):
    # Compute the distance between (longitude, latitude) and (longitude + 1, latitude)
    point1 = (latitude, 0)  # Latitude, Longitude
    point2 = (latitude, 1)  # Latitude, Longitude + 1 degree
    dx = geodesic(point1, point2).meters  # Distance in meters
    return dx


germany = gpd.read_file(germany_shp).to_crs("epsg:4326")
lauspree = gpd.read_file(lauspree_shp).to_crs("epsg:4326")
ingo = gpd.read_file(ingo_shp).to_crs("epsg:4326")
lc = gpd.read_file(lc_shp).to_crs("epsg:4326")
cities_ingo = gpd.read_file(fp_cities_ingo).to_crs("epsg:4326")
cities_lauspree = gpd.read_file(fp_cities_lauspree).to_crs("epsg:4326")
biosres_lauspree = gpd.read_file(fp_biosres_lauspree).to_crs("epsg:4326")
counties_lauspree = gpd.read_file(fp_counties_lauspree).to_crs("epsg:4326")
counties_ingo = gpd.read_file(fp_counties_ingo).to_crs("epsg:4326")

# Define bounding boxes for study areas
laus_bbox = lauspree.total_bounds  # (minx, miny, maxx, maxy)
ingo_bbox = ingo.total_bounds

fig = plt.figure(
    # layout="constrained",
    figsize=(12, 5.415),
)

# Create a Matplotlib figure with maps arranged vertically
ax = fig.subplot_mosaic(
    [
        ["A", "B", "C"],
        ["BLANK", "B", "C"],
    ],
    empty_sentinel="BLANK",
    width_ratios=[1, 2, 2],
    height_ratios=[1, 1],
)


# Create a FontProperties object with the desired fontsize for the scalebar
font_properties = {"size": 10}

# Plot Germany and study areas
germany.plot(color="none", linewidth=lw_ger, edgecolor="k", ax=ax["A"])
lauspree.plot(color="red", linewidth=0, ax=ax["A"])
ingo.plot(color="red", linewidth=0, ax=ax["A"])
ax["A"].set_title(r"$\mathbf{A\ }$" + "Germany", loc="left")
ax["A"].set_box_aspect(box_aspect)

# # Apply degree formatter
# ax["A"].xaxis.set_major_formatter(FuncFormatter(degree_formatter))
# ax["A"].yaxis.set_major_formatter(FuncFormatter(degree_formatter_lat))

# Remove tick labels from Map A
ax["A"].set_xticklabels([])
ax["A"].set_yticklabels([])

# Remove ticks from Map A
ax["A"].set_xticks([])
ax["A"].set_yticks([])

ax["A"].tick_params(
    which="both",  # both major and minor ticks are affected
    bottom=False,  # ticks along the bottom edge are off
    top=False,  # ticks along the top edge are off
    left=False,  # ticks along the left edge are off
    labelbottom=False,
)  # labels along the bottom edge are off

# ax["A"].axis("off") # set all axis including frame off

# add north arrow
# load a png image for the north arrow
north_arrow_image = img.imread("X:/SmartArea/python/gis_source/north_arrow_halo.png")
# ax_north_a = inset_axes(
#     ax["A"],
#     width="6%",
#     height="6%",
#     loc="upper right",
#     bbox_to_anchor=(-0.03, -0.02, 1, 1),
#     bbox_transform=ax["A"].transAxes,
# )
# ax_north_a.imshow(north_arrow_image)  # plot north arrow image on inset ax
# ax_north_a.axis("off")  # turn off all axes and ticks etc. for north arrow

latitude_center_ger = (
    germany.total_bounds[1] + germany.total_bounds[3]
) / 2  # Avg of miny and maxy
dx_ger = compute_dx_for_latitude(latitude_center_ger)

# # add a scalebar
# scalebar_a = ScaleBar(
#     dx=dx_ger,
#     location="lower right",
#     box_alpha=1,
#     scale_loc="top",
#     font_properties=font_properties,
# )
# ax["A"].add_artist(scalebar_a)

# Annotate the two regions in map A with halo effect
lauspree_center = (
    (laus_bbox[0] + laus_bbox[2]) / 2,
    (laus_bbox[1] + laus_bbox[3]) / 2,
)  # Center of Lausitz-Spreewald
ingo_center = (
    (ingo_bbox[0] + ingo_bbox[2]) / 2,
    (ingo_bbox[1] + ingo_bbox[3]) / 2,
)  # Center of Ingolstadt

lauspree_annotation = ax["A"].annotate(
    "Lausitz-Spreewald",
    xy=lauspree_center,
    xytext=(lauspree_center[0] - 2.5, lauspree_center[1] + 1),
    arrowprops=dict(facecolor="black", arrowstyle="-"),
    fontsize=10,
    ha="center",
)
lauspree_annotation.set_path_effects(
    [path_effects.Stroke(linewidth=3, foreground="white"), path_effects.Normal()]
)

ingo_annotation = ax["A"].annotate(
    "Ingolstadt",
    xy=ingo_center,
    xytext=(ingo_center[0], ingo_center[1] + 1),
    arrowprops=dict(facecolor="black", arrowstyle="-"),
    fontsize=10,
    ha="center",
)
ingo_annotation.set_path_effects(
    [path_effects.Stroke(linewidth=3, foreground="white"), path_effects.Normal()]
)

# Plot detailed map of the region for Map B
lauspree.plot(
    color="none", edgecolor="black", linewidth=lw_regions, ax=ax["B"], zorder=5
)
# plot biosphere reserve
biosres_lauspree.plot(
    color="none", edgecolor="black", lw=1, hatch="///", ax=ax["B"], zorder=6
)
# plot counties
counties_lauspree.plot(
    color="none",
    linewidth=lw_counties,
    ax=ax["B"],
    edgecolor="black",
    linestyle=ls_counties,
    zorder=4,
)

# Plot county names from the "FIRST_BEZ_" column
for _, row in counties_lauspree.iterrows():
    # Get the centroid of the county geometry for label placement
    centroid = row.geometry.representative_point()
    county_name = row["FIRST_BEZ_"]  # Get the county name from the column

    if county_name == "Cottbus":
        continue
    elif county_name == "Spree-Neiße":
        offset_x = 0.325
        offset_y = -0.14
    elif county_name == "Oberspreewald-Lausitz":
        offset_x = 0
        offset_y = 0.01
    elif county_name == "Dahme-Spreewald":
        offset_x = 0.005
        offset_y = -0.01
    elif county_name == "Elbe-Elster":
        offset_x = 0
        offset_y = 0.015

    # Add the text label to the map
    ax["B"].text(
        centroid.x + offset_x,  # X-coordinate of the centroid
        centroid.y + offset_y,  # Y-coordinate of the centroid
        county_name,  # The name of the county
        font_properties={
            "style": "italic",
        },
        color="grey",
        fontsize=7,  # Adjust font size as needed
        ha="center",  # Horizontal alignment
        va="center",  # Vertical alignment
        path_effects=[
            path_effects.Stroke(linewidth=2, foreground="white"),  # Add halo effect
            path_effects.Normal(),
        ],
        zorder=10,  # Ensure the text is above other elements
    )

# plot cities on map
cities_lauspree.plot(
    color="black",
    ax=ax["B"],
    markersize=ms_cities,
    path_effects=[
        path_effects.Stroke(linewidth=3, foreground="white"),
        path_effects.Normal(),
    ],
    zorder=7,
)
city_names_lauspree = cities_lauspree["name"].copy()
geometries_cities_lauspree = cities_lauspree["geometry"].copy()

# plot labels for each point using their geometry
for n, g in zip(city_names_lauspree, geometries_cities_lauspree):
    xy = g.coords[0]
    if n == "Forst (Lausitz)":
        offset_x, offset_y = -0.075, -0.075  # Special offset for "Forst (Lausitz)"
    elif n == "Herzberg (Elster)":
        offset_x, offset_y = 0.075, 0.025  # Special offset for "Herzberg (Elster)"
    else:
        offset_x, offset_y = 0, 0.025  # Default offset
    ax["B"].text(
        xy[0] + offset_x,
        xy[1] + offset_y,
        n,
        ha="center",
        va="bottom",
        fontsize=fontsize_cities,
        path_effects=[
            path_effects.Stroke(linewidth=3, foreground="white"),
            path_effects.Normal(),
        ],
        zorder=10,
    )
# set title and ticks
ax["B"].set_title(r"$\mathbf{B\ }$" + "Lausitz-Spreewald", loc="left")
ax["B"].set_box_aspect(box_aspect)
# Format tick labels for Map B
ax["B"].tick_params(
    axis="both", which="major", labelsize=8, labelcolor="grey", direction="in"
)
ax["B"].tick_params(
    axis="y",
    labelrotation=90,
)
for label in ax["B"].get_yticklabels():
    label.set_verticalalignment("center")  # Center the labels vertically
ax["B"].xaxis.set_major_formatter(FuncFormatter(degree_formatter))
ax["B"].yaxis.set_major_formatter(FuncFormatter(degree_formatter_lat))


# add north arrow
ax_north_b = inset_axes(
    ax["B"],
    width="10%",
    height="10%",
    loc="upper right",
    bbox_to_anchor=(-0.03, -0.02, 1, 1),
    bbox_transform=ax["B"].transAxes,
)
ax_north_b.imshow(north_arrow_image)  # plot north arrow image on inset ax
ax_north_b.axis("off")  # turn off all axes and ticks etc. for north arrow

latitude_center_lauspree = (
    lauspree.total_bounds[1] + lauspree.total_bounds[3]
) / 2  # Avg of miny and maxy
dx_lau = compute_dx_for_latitude(latitude_center_ger)

# add a scalebar
scalebar_b = ScaleBar(
    dx=dx_lau,
    location="lower right",
    box_alpha=1,
    scale_loc="top",
    font_properties=font_properties,
)
ax["B"].add_artist(scalebar_b)

# Plot detailed map of the region for Map C
ingo.plot(color="none", linewidth=lw_regions, ax=ax["C"], zorder=5)
# plot counties
counties_ingo.plot(
    color="none",
    linewidth=lw_counties,
    ax=ax["C"],
    edgecolor="black",
    linestyle=ls_counties,
    zorder=4,
)

# Plot county names from the "BEZ_KRS" column
for _, row in counties_ingo.iterrows():
    # Get the centroid of the county geometry for label placement
    centroid = row.geometry.representative_point()
    county_name = row["BEZ_KRS"]  # Get the county name from the column

    if county_name == "Ingolstadt":
        continue
    elif county_name == "Pfaffenhofen a.d. Ilm":
        offset_x = 0.001
        offset_y = 0

    # Add the text label to the map
    ax["C"].text(
        centroid.x + offset_x,  # X-coordinate of the centroid
        centroid.y + offset_y,  # Y-coordinate of the centroid
        county_name,  # The name of the county
        font_properties={
            "style": "italic",
        },
        color="grey",
        fontsize=7,  # Adjust font size as needed
        ha="center",  # Horizontal alignment
        va="center",  # Vertical alignment
        path_effects=[
            path_effects.Stroke(linewidth=2, foreground="white"),  # Add halo effect
            path_effects.Normal(),
        ],
        zorder=10,  # Ensure the text is above other elements
    )


# plot cities
cities_ingo.plot(
    color="black",
    ax=ax["C"],
    markersize=ms_cities,
    path_effects=[
        path_effects.Stroke(linewidth=3, foreground="white"),
        path_effects.Normal(),
    ],
    zorder=7,
)
city_names_ingo = cities_ingo["name"].copy()
geometries_cities_ingo = cities_ingo["geometry"].copy()

# plot labels for each point using their geometry
for n, g in zip(city_names_ingo, geometries_cities_ingo):
    xy = g.coords[0]
    if n == "Neuburg an der Donau":
        offset_x, offset_y = 0, -0.035  # Special offset for "Neuburg an der Donau"
    else:
        offset_x, offset_y = 0, 0.015  # Default offset
    ax["C"].text(
        xy[0] + offset_x,
        xy[1] + offset_y,
        n,
        ha="center",
        va="bottom",
        fontsize=fontsize_cities,
        path_effects=[
            path_effects.Stroke(linewidth=3, foreground="white"),
            path_effects.Normal(),
        ],
        zorder=10,
    )

ax["C"].set_title(r"$\mathbf{C\ }$" + "Ingolstadt", loc="left")
ax["C"].set_box_aspect(box_aspect)
# Format tick labels for Map C
ax["C"].tick_params(
    axis="both", which="major", labelsize=8, labelcolor="grey", direction="in"
)
ax["C"].tick_params(
    axis="y",
    labelrotation=90,
)
for label in ax["C"].get_yticklabels():
    label.set_verticalalignment("center")  # Center the labels vertically
ax["C"].xaxis.set_major_formatter(FuncFormatter(degree_formatter))
ax["C"].yaxis.set_major_formatter(FuncFormatter(degree_formatter_lat))


# add north arrow
ax_north_c = inset_axes(
    ax["C"],
    width="10%",
    height="10%",
    loc="upper right",
    bbox_to_anchor=(-0.03, -0.02, 1, 1),
    bbox_transform=ax["C"].transAxes,
)
ax_north_c.imshow(north_arrow_image)  # plot north arrow image on inset ax
ax_north_c.axis("off")  # turn off all axes and ticks etc. for north arrow

latitude_center_ingo = (
    ingo.total_bounds[1] + ingo.total_bounds[3]
) / 2  # Avg of miny and maxy
dx_ing = compute_dx_for_latitude(latitude_center_ger)

# add a scalebar
scalebar_c = ScaleBar(
    dx=dx_ing,
    location="lower right",
    box_alpha=1,
    scale_loc="top",
    font_properties=font_properties,
)
ax["C"].add_artist(scalebar_c)

# Reducing the number of ticks for longitude (x-axis) and latitude (y-axis)
for ax_key in ["A", "B", "C"]:
    ax[ax_key].xaxis.set_major_locator(
        mticker.MaxNLocator(2)
    )  # At most i ticks on the x-axis
    ax[ax_key].yaxis.set_major_locator(
        mticker.MaxNLocator(4)
    )  # At most i ticks on the y-axis

# Clip the land cover data to the bounding box of each region for the detailed maps
lausitz_bbox = (
    ax["B"].get_xlim(),
    ax["B"].get_ylim(),
)  # Get the x and y limits of the Lausitz-Spreewald plot
ingo_bbox = (
    ax["C"].get_xlim(),
    ax["C"].get_ylim(),
)  # Get the x and y limits of the Ingolstadt plot

# Save the original axis limits (before plotting land cover)
lausitz_xlim, lausitz_ylim = ax["B"].get_xlim(), ax["B"].get_ylim()
ingo_xlim, ingo_ylim = ax["C"].get_xlim(), ax["C"].get_ylim()

# Clip land cover data to plot bounds for Lausitz-Spreewald
lc_lausitz_clipped = lc.cx[
    lausitz_bbox[0][0] : lausitz_bbox[0][1], lausitz_bbox[1][0] : lausitz_bbox[1][1]
].copy()
lc_lausitz_clipped["class"] = lc_lausitz_clipped["Code_18"].astype(str).str[0]

class_names = {
    "1": "Artificial\nsurfaces",
    "2": "Agricultural\nareas",
    "3": "Forest and\nseminatural\nareas",
    "4": "Wetlands",
    "5": "Water bodies",
}

lc_lausitz_clipped["class_name"] = lc_lausitz_clipped["class"].map(class_names)

class_colors = {
    "1": "indianred",
    "2": "peachpuff",
    "3": "forestgreen",
    "4": "paleturquoise",
    "5": "cornflowerblue",
}

lc_lausitz_clipped["color"] = lc_lausitz_clipped["class"].map(class_colors)

lc_lausitz_grouped = lc_lausitz_clipped.dissolve(by="class")
lc_lausitz_grouped.plot(
    color=lc_lausitz_grouped["color"], linewidth=0, ax=ax["B"], legend=True, zorder=1
)

# Clip land cover data to plot bounds for Ingolstadt
lc_ingo_clipped = lc.cx[
    ingo_bbox[0][0] : ingo_bbox[0][1], ingo_bbox[1][0] : ingo_bbox[1][1]
].copy()
lc_ingo_clipped["class"] = lc_ingo_clipped["Code_18"].astype(str).str[0]

lc_ingo_clipped["class_name"] = lc_ingo_clipped["class"].map(class_names)

lc_ingo_clipped["color"] = lc_ingo_clipped["class"].map(class_colors)

lc_ingo_grouped = lc_ingo_clipped.dissolve(by="class")
lc_ingo_grouped.plot(
    color=lc_ingo_grouped["color"], linewidth=0, ax=ax["C"], legend=True, zorder=1
)

# Restore the axis limits to the original ones (to prevent resizing)
ax["B"].set_xlim(lausitz_xlim)
ax["B"].set_ylim(lausitz_ylim)
ax["C"].set_xlim(ingo_xlim)
ax["C"].set_ylim(ingo_ylim)

# Add a legend with class names and colors below map A
handles = [
    mpatches.Rectangle((0, 0), 1, 1, color=color) for color in class_colors.values()
]
labels = list(class_names.values())

fig.legend(
    handles=handles,
    labels=labels,
    title="Land Cover",
    title_fontproperties={"weight": "bold"},  # Make the title bold
    loc="lower left",  # Position the legend below map A
    bbox_to_anchor=(0.022, 0.05),  # Adjust position relative to the figure
    fontsize=10,
    frameon=False,
)

# Add a legend for the regions, counties, and district cities below Map A
region_patch = mpatches.Patch(fc="none", ec="black", lw=lw_regions, label="Region")
county_patch = mpatches.Patch(
    fc="none", ec="black", lw=lw_counties, linestyle=ls_counties, label="District"
)
city_patch = Line2D(
    [0],
    [0],
    color="black",
    marker="o",
    linestyle="None",
    markersize=6,
    label="District\ncapital",
)
bios_patch = mpatches.Patch(
    fc="none",
    ec="black",
    hatch="///",
    lw=lw_regions,
    label="UNESCO\nbiosphere\nreserve",
)

fig.legend(
    handles=[region_patch, county_patch, city_patch, bios_patch],
    loc="lower left",  # Position the legend below Map A
    bbox_to_anchor=(0.133, 0.1165),  # Adjust position relative to the figure
    fontsize=10,
    frameon=False,
    title="Study region",
    title_fontproperties={"weight": "bold"},  # Make the title bold
)

# fig_nr = "1"

# fig.suptitle(f"Figure {fig_nr}", x=0.02, y=0.97, ha="left", fontsize=12, weight="bold")

# Adjust layout and show the plot
plt.tight_layout()

plt.savefig(
    "X:/SmartArea/python/plots/region_overview.png", dpi=1200, bbox_inches="tight"
)
plt.show()
