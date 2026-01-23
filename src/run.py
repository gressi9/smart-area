# run

from main import ingo, lauspree

# ingo.pipeline.run("toniplot.start_plotting", AC=[2210], save=False)

# ingo.pipeline.run(
#     "ls.create_lq",
#     # AC=[3110],
#     save=False,
#     cascade=False,
# )


# lauspree.plot.plot(
#     kind="comparison",
#     mode="single",
#     energy="wind",
#     language="en",
#     region_title=True,
#     comparison_legend=False,
#     save=False,
#     # simple_ticks=True,
# )


# lauspree.paths.raster_mean_subset_out(energy="wind", subset="Natur", data="column", column="field")

# lauspree.raster.raster_mean_subset_by_id("wind", "columns", "field", save=False)

# lauspree.paths.gis_means_out("landscapes")

# lauspree.raster.gis_means("landscapes", save=True)

# for energy in ingo.energy:
#     lauspree.pipeline.run("raster.rasterize", group="id", energy=energy, save=True, overwrite=False, cascade=False)

ingo.stats.friedman_test("wind", "fdr_bh", True, True, False)
