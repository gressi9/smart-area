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

lauspree.pipeline.run(
    "ls.create_full_lq",
    overwrite=True,
    cascade=True,
    save=True,
    save_format="shp",
)
