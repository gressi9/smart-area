# run

from src.main import ingo, lauspree

# ingo.toniplot.start_plotting(AC=[2210], save = False)

# ingo.pipeline.run("toniplot.start_plotting", AC=[2210], save=False)

ingo.pipeline.run(
    "ls.create_lq",
    # AC=[3110],
    save=False,
    cascade=False,
)

# lauspree.ls.create_ls()

# lauspree.ls.create_lq_dict()

# print(lauspree.ls.lq_dict)

# ingo.ls._create_ls_output()
