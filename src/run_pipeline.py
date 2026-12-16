# run_pipeline.py

import argparse
import ast

from config import ingo_config, lauspree_config


REGIONS = {
    "ingo": ingo_config,
    "lauspree": lauspree_config,
}


def main():
    parser = argparse.ArgumentParser(description="Run the spatial pipeline.")
    parser.add_argument(
        "--region",
        required=True,
        choices=REGIONS.keys(),
        help="Region to run the pipeline for",
    )
    parser.add_argument(
        "--step",
        required=True,
        help="Pipeline step to run (e.g. 'ls.create_ls')",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Force re-run even if outputs exist",
    )
    parser.add_argument(
        "--cascade",
        action="store_true",
        help="Cascade overwrite into dependencies",
    )
    parser.add_argument(
        "--set",
        dest="params",
        action="append",
        help="Additional step kwargs as KEY=VALUE (can be passed multiple times). "
        "Values will be parsed as Python literals when possible.",
    )

    args = parser.parse_args()

    from main import Main

    cfg = REGIONS[args.region]

    app = Main(
        region=cfg.name,
        short=cfg.short,
        crs=cfg.crs,
        crs_name=cfg.crs_name,
    )

    # parse params into dict
    step_kwargs = {}
    if getattr(args, "params", None):
        for p in args.params:
            if "=" not in p:
                parser.error(f"Invalid --set parameter '{p}'; expected KEY=VALUE")
            k, v = p.split("=", 1)
            k = k.strip()
            v = v.strip()
            # try to parse value into Python literal (int/float/bool/list/dict)
            try:
                v_parsed = ast.literal_eval(v)
            except Exception:
                v_parsed = v
            step_kwargs[k] = v_parsed

    # ✅ Run pipeline step
    app.pipeline.run(
        args.step,
        overwrite=args.overwrite,
        cascade=args.cascade,
        **step_kwargs,
    )


if __name__ == "__main__":
    main()
