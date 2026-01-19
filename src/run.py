# run

from main import ingo, lauspree

# ingo.toniplot.start_plotting(AC=[2210], save = False)

# ingo.pipeline.run("toniplot.start_plotting", AC=[2210], save=False)

# ingo.pipeline.run(
#     "ls.create_lq",
#     # AC=[3110],
#     save=False,
#     cascade=False,
# )

# lauspree.ls.create_ls()

# lauspree.ls.create_lq_dict()

# print(lauspree.ls.lq_dict)

# ingo.ls._create_ls_output()

# ingo.plot.plot(
#     kind="mean",
#     mode="single",
#     energy="pv",
#     language="de",
#     region_title=True,
#     save=False,
#     # simple_ticks=True,
# )

agreement = "free"

# ingo.paths._map_out(
#     kind="agreement",
#     agreement=agreement,
#     # cluster="1",
#     energy="wind",
#     language="en",
#     double=False,
#     scenario="nature",
# )  # Example usage

# ingo.paths.plot_boxplot_out(
#     energy="wind", input_data="region", language="en"
# )  # Example usage

ingo.stats.friedman_test("wind", "fdr_bh", True, False, False)
