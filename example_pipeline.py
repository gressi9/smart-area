from pipeline import Pipeline
import os
import time


def create_shape(energy, how, random):
    results = {}
    time.sleep(1.11111)
    for change in [0, 1]:
        fn = f"shape_{energy}_{how}_{random}_{change}.txt"
        with open(fn, "w") as f:
            f.write(f"shape for {energy} ({how} {random}) change={change}\n")
        results[change] = fn
    return results


def rasterize_shape(energy, how):
    time.sleep(2.22151)
    results = {}
    for test in [1, 2, 3]:
        fn = f"raster_{energy}_{how}_{test}.txt"
        with open(fn, "w") as f:
            f.write(f"rasterized for {energy} ({how})\n")
        results[test] = fn
    return results


# def rasterize_shape(energy, how):
#     time.sleep(2.22151)
#     fn = f"raster_{energy}_{how}.txt"
#     with open(fn, "w") as f:
#         f.write(f"rasterized for {energy} ({how})\n")
#     return fn


def analyze_energy(energy, k):
    time.sleep(2.2)
    fn = f"analysis_{energy}_{k}.txt"
    with open(fn, "w") as f:
        f.write(f"analysis of {energy} with k={k}\n")
    return fn


p = Pipeline()
p.add_step(
    "shape",
    create_shape,
    output={
        0: "shape_{energy}_{how}_{random}_0.txt",
        1: "shape_{energy}_{how}_{random}_1.txt",
    },
)
p.add_step(
    "rasterize",
    rasterize_shape,
    output={
        1: "raster_{energy}_{how}_1.txt",
        2: "raster_{energy}_{how}_2.txt",
        3: "raster_{energy}_{how}_3.txt",
    },
    deps=["shape"],
)
p.add_step(
    "analyze",
    analyze_energy,
    output="analysis_{energy}_{k}.txt",
    deps=[{"name": "rasterize", "args": {"energy": "{energy}", "how": "{how}"}}],
)

# Run pipeline
p.run("analyze", energy="wind", how=345, random=898, k=9, cascade=False, dry_run=False)
