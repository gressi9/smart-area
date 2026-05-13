# run

import os

os.environ["PROJ_LIB"] = r"C:\OSGeo4W\share\proj"

from main import ingo, lauspree

# ingo.res.overlay_shapes_restriction(
#     "wind", res_to_create="free", save_format="geojson", save=True
# )

ingo.res.merge_full_restriction_map("pv", save_format="geojson", save=True)

# for energy in ["pv", "wind"]:
# ingo.pipeline.run(
#     # "res.overlay_shapes_restriction",
#     # "res.create_pv_centroids",
#     "res.merge_full_restriction_map",
#     # "neg.comparison",
#     # "neg.rasterize_shape_restrictions",
#     # group="landscapes",
#     # data="cluster",
#     # column="field",
#     energy="pv",
#     # res_to_create="free",
#     # how="1",
#     save=True,
#     save_format="geojson",
#     overwrite=True,
#     cascade=False,
# )

# ingo.plot.plot(
#     kind="comparison",
#     energy="pv",
#     # comparison="nomatch",
#     mode="triple",
#     full_frame=False,
#     save=False,
#     language="de",
# )

# ingo.plot.plot(kind="match", energy="pv", mode="single", save=False)
