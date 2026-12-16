# run

import os

os.environ["PROJ_LIB"] = r"C:\OSGeo4W\share\proj"

from main import ingo, lauspree

# for energy in ["pv", "wind"]:
#     for scenario in ["species", "aesthetic"]:
#         ingo.pipeline.run(
#             # "res.select_restrictions_shape",
#             # "res.overlay_shapes_restriction",
#             # "res.create_pv_centroids",
#             "res.merge_full_restriction_map",
#             # "neg.comparison",
#             # "neg.rasterize_shape_restrictions",
#             # group="landscapes",
#             # data="cluster",
#             # column="field",
#             energy=energy,
#             # res_to_create="free",
#             # how="1",
#             save=True,
#             save_format="shp",
#             overwrite=True,
#             cascade=False,
#             scenario=scenario,
#         )

# for scenario in ["species", "aesthetic"]:
#     ingo.pipeline.run(
#         # "res.select_restrictions_shape",
#         # "res.overlay_shapes_restriction",
#         "res.create_pv_centroids",
#         # "res.merge_full_restriction_map",
#         # "neg.comparison",
#         # "neg.rasterize_shape_restrictions",
#         # group="landscapes",
#         # data="cluster",
#         # column="field",
#         energy="pv",
#         # res_to_create="free",
#         # how="1",
#         save=True,
#         save_format="shp",
#         overwrite=True,
#         cascade=False,
#         scenario=scenario,
#     )

# ingo.pipeline.run(
#     "ls.create_full_lq",
#     overwrite=True,
#     cascade=True,
#     save=True,
#     save_format="shp",
# )

# lauspree.neg.comparison("pv", None, True)
# for energy in ["wind", "pv"]:
#     ingo.pipeline.run(
#         "neg.comparison",
#         energy=energy,
#         save=True,
#         overwrite=True,
#         cascade=False,
#     )

# ingo.data.get_count("field", printer=True, save=True)

# ingo.plot.plot(
#     kind="field",
#     field="Natur- und Artenschutz",
#     mode="double",
#     language="de",
#     simple_ticks=True,
#     region_title=False,
#     save=True,
# )

# ingo.data.get_count("field", "field", printer=True, save=False)
# ingo.plot.plot(
#     kind="mean",
#     mode="double",
#     language="de",
#     # restriction="merged",
#     # level="merged",
#     save=True,
#     region_title=True,
# )

# for energy in ["wind", "pv"]:
#     ingo.res.calculate_overlay_areas(energy=energy)

# for energy in ["wind", "pv"]:
#     lauspree.res.calculate_overlay_areas(energy=energy)

# ingo.plot.get_raster_min_max(
#     kind="mean",
#     mode="double",
#     language="de",
# )

lauspree.plot.plot(
    kind="comparison", mode="triple", save=True, language="de", energy="pv"
)
