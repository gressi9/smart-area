# run

import os

os.environ["PROJ_LIB"] = r"C:\OSGeo4W\share\proj"

from main import ingo, lauspree

ingo.ls.create_ls(save=True, save_format="geojson")

# for energy in ["pv", "wind"]:
#     ingo.pipeline.run(
#         "raster.raster_mean",
#         # "neg.comparison",
#         # "neg.rasterize_shape_restrictions",
#         group="landscapes",
#         # data="cluster",
#         # column="field",
#         energy=energy,
#         # how="1",
#         save=True,
#         # overwrite=True,
#     )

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
