# pipeline/logger.py

import sys
import datetime


class PipelineLogger:
    def __init__(self, verbose=True, use_emoji=True):
        self.verbose = verbose
        self.use_emoji = use_emoji

    # ---- basic logging primitives ----
    def info(self, message):
        if self.verbose:
            print(message)

    def warn(self, message):
        prefix = "⚠️  " if self.use_emoji else "WARNING: "
        print(prefix + message, file=sys.stderr)

    def error(self, message):
        prefix = "❌  " if self.use_emoji else "ERROR: "
        print(prefix + message, file=sys.stderr)

    def debug(self, message):
        # use environment variable or separate level later
        if self.verbose:
            print("DEBUG: " + message)

    # ---- pretty print helpers ----
    def print_pipeline_start(self, name, region=None):
        prefix = "🚀  " if self.use_emoji else "START: "
        region_info = f"{region}" if region else ""
        self.info(
            f"{prefix}Starting pipeline execution for {name} and {region_info}...\n"
        )

    def print_skip_executed(self, name):
        prefix = "⏭️  " if self.use_emoji else "SKIP: "
        self.info(f"{prefix}Skipping already executed step '{name}' in current run.")

    def print_nofile(self, name):
        prefix = "📑  " if self.use_emoji else "NOFILE: "
        self.info(f"{prefix}Output for step '{name}' does not exist. Running step...")

    def print_outdated(self, name, out_print):
        prefix = "⚠️  " if self.use_emoji else "OUTDATED: "
        self.info(
            f"{prefix}Output for step '{name}' at '{out_print}' is outdated (dependency newer). Rebuilding..."
        )

    def print_overwrite(self, name, out_print):
        prefix = "🔄  " if self.use_emoji else "OVERWRITE: "
        self.info(
            f"{prefix}Overwriting existing output for step '{name}' at '{out_print}'..."
        )

    def print_exists(self, name, out_print):
        prefix = "🆗  " if self.use_emoji else "EXISTS: "
        self.info(
            f"{prefix}Output for step '{name}' already exists at '{out_print}'. Skipping execution."
        )

    def print_all_exist(self):
        prefix = "🟢  " if self.use_emoji else "ALL EXIST: "
        self.info(
            f"{prefix}All pipeline steps already exist and are up-to-date. No steps to run."
        )

    def print_run_step(self, name):
        prefix = "▶️  " if self.use_emoji else "RUN: "
        self.info(f"{prefix}Running step '{name}'...")

    def print_step_complete(self, name, out_print, duration, used_kwargs):
        prefix = "✅  " if self.use_emoji else "COMPLETE: "
        self.info(
            f"{prefix}Step '{name}' completed and file '{out_print}' with parameters {used_kwargs} created. ({duration})"
        )

    def print_totaltime(self, name, duration):
        prefix = "⏱️  " if self.use_emoji else "TIME: "
        self.info(f"\n{prefix}Total time for pipeline '{name}': {duration}")

    def print_pipeline_end(self):
        prefix = "🏁  " if self.use_emoji else "END: "
        self.info(f"\n{prefix}Pipeline execution completed.\n")
