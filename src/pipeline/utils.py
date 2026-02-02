# pipeline/utils.py

from datetime import timedelta
import inspect
import os

from .exceptions import ArgumentError


def abspath(path: str) -> str:
    """Expand and normalize paths (~, $VARS, etc.)."""
    return os.path.abspath(os.path.expandvars(os.path.expanduser(path)))


def format_output_template(template, **kwargs):
    """
    Format output templates (string or dict) with given kwargs.
    Returns the formatted output (same structure as template).
    """
    if template is None:
        return None
    if isinstance(template, str):
        return template.format(**kwargs)
    if isinstance(template, dict):
        result = {}
        for k, v in template.items():
            if callable(v):
                # If value is callable, it's handled elsewhere - skip formatting
                result[k] = v
            elif isinstance(v, str):
                result[k] = v.format(**kwargs)
            else:
                result[k] = v
        return result
    raise TypeError("unexpected template type")


def filter_func_args(func, kwargs):
    """Filter kwargs to match the function signature and check required args."""
    sig = inspect.signature(
        func
    )  # get name of the function, its parameters, their data types , default values and the return type
    accepted = sig.parameters

    # Keep only accepted arguments
    filtered = {k: v for k, v in kwargs.items() if k in accepted}

    # check for required arguments (ignore 'self' for bound methods)
    required = [
        name
        for name, p in accepted.items()
        if name != "self"
        and p.default is inspect._empty
        and p.kind
        in (inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY)
    ]

    missing = [r for r in required if r not in filtered]
    if missing:
        raise ArgumentError(
            f"Missing required arguments for '{getattr(func, '__name__', str(func))}': {', '.join(missing)}"
        )

    return filtered


def get_mtime(path) -> float | None:
    """Get the modification time of a file, or None if it doesn't exist."""
    return os.path.getmtime(path) if os.path.exists(path) else None


def is_outdated(pipeline, step_name, output, deps, current_args=None, debug=False):
    """
    Check if the output is outdated:
    - any output file missing → outdated
    - any output file older than any dependency → outdated
    - any output file externally modified → outdated

    Parameters:
        pipeline: Pipeline instance
        step_name: Name of the current step
        output: Output specification (path, dict of paths, etc.)
        deps: List of dependency specifications
        current_args: Arguments for the current run (used for resolving templates)
        debug: Enable debug output
    """
    if current_args is None:
        current_args = pipeline._current_args

    def _collect_paths(obj):
        if not obj:
            return []
        if isinstance(obj, (str, bytes, os.PathLike)):
            return [os.path.abspath(obj)]
        if isinstance(obj, dict):
            paths = []
            for v in obj.values():
                if isinstance(v, (str, bytes, os.PathLike)):
                    paths.append(os.path.abspath(v))
            return paths
        return []

    # Determine output paths
    out_paths = _collect_paths(output)
    if not out_paths:
        last = pipeline.steps.get(step_name, {}).get("last_output")
        out_paths = _collect_paths(last)
    if not out_paths:
        return False

    # If any output missing → outdated
    if not all(os.path.exists(p) for p in out_paths):
        return True

    # Get output mtimes
    output_mtimes = [get_mtime(p) for p in out_paths if get_mtime(p) is not None]
    if not output_mtimes:
        return False

    if debug:
        print(f"\n🔍 DEBUG: Checking if '{step_name}' is outdated")
        print(f"  Current args for this check: {current_args}")
        print(f"  Output files ({len(out_paths)} total):")
        for p in out_paths[:3]:  # show first 3
            print(f"    - {os.path.basename(p)}: mtime={get_mtime(p)}")
        if len(out_paths) > 3:
            print(f"    ... and {len(out_paths) - 3} more")
        print(f"  Oldest output: {min(output_mtimes)}")  # type: ignore

    # Check dependencies
    for dep in deps:
        dep_name = dep["name"]
        dep_out_template = pipeline.steps.get(dep_name, {}).get("output")
        dep_paths = []

        if debug:
            print(f"\n  Checking dependency '{dep_name}':")

        # Merge dependency-specific args with current args
        dep_args_merged = current_args.copy()
        if dep.get("args"):
            # Format any string values in dep args
            for k, v in dep["args"].items():
                if isinstance(v, str):
                    try:
                        dep_args_merged[k] = v.format(**current_args)
                    except KeyError:
                        dep_args_merged[k] = v
                else:
                    dep_args_merged[k] = v

        # Always try to resolve dependency output with merged args
        if dep_out_template:
            try:
                # handle callable templates (bound method or function)
                if callable(dep_out_template):
                    owner = getattr(pipeline.steps[dep_name]["func"], "__self__", None)
                    try:
                        dep_out = (
                            dep_out_template(owner, **dep_args_merged)
                            if owner is not None
                            else dep_out_template(**dep_args_merged)
                        )
                        if debug:
                            print(f"    Resolved dependency output with merged args")
                    except Exception as e:
                        dep_out = None
                        if debug:
                            print(f"    Failed to resolve with merged args: {e}")
                else:
                    # string/dict templates
                    dep_out = format_output_template(
                        dep_out_template, **dep_args_merged
                    )
                dep_paths = _collect_paths(dep_out) if dep_out is not None else []
            except Exception as e:
                dep_paths = []
                if debug:
                    print(f"    Exception resolving template: {e}")

        # Fallback to last_output only if template resolution failed
        if not dep_paths:
            dep_paths = _collect_paths(
                pipeline.steps.get(dep_name, {}).get("last_output")
            )
            if debug and dep_paths:
                print(f"    Using last_output (fallback) - {len(dep_paths)} files")

        if not dep_paths:
            continue

        dep_paths_exist = [p for p in dep_paths if os.path.exists(p)]
        if not dep_paths_exist:
            continue

        dep_mtimes = [get_mtime(p) for p in dep_paths_exist if get_mtime(p) is not None]
        if not dep_mtimes:
            continue

        if debug:
            print(f"  Dependency '{dep_name}' ({len(dep_paths_exist)} files exist):")
            for p in dep_paths_exist[:3]:  # show first 3
                print(f"    - {os.path.basename(p)}: mtime={get_mtime(p)}")
            if len(dep_paths_exist) > 3:
                print(f"    ... and {len(dep_paths_exist) - 3} more")
            print(f"  Newest dependency: {max(dep_mtimes)}")  # type: ignore

        # If the newest dependency is newer than the oldest output → outdated
        newest_dep = max(dep_mtimes)  # type: ignore
        oldest_out = min(output_mtimes)  # type: ignore
        if newest_dep > oldest_out:
            if debug:
                import datetime

                print(
                    f"  ❌ OUTDATED: newest dep ({datetime.datetime.fromtimestamp(newest_dep)}) > oldest out ({datetime.datetime.fromtimestamp(oldest_out)})"
                )
            return True

    # Check external modification: compare current mtimes to last recorded
    # Only check files that were actually recorded in the previous run (same output set)
    last_recorded = pipeline.steps.get(step_name, {}).get("_last_output_mtimes")
    if last_recorded:
        for p in out_paths:
            if (
                os.path.exists(p) and p in last_recorded
            ):  # Only check if file was in previous run
                mtime = get_mtime(p)
                recorded_mtime = last_recorded.get(p)
                # Skip check if recorded mtime is None (wasn't properly recorded)
                if recorded_mtime is not None and recorded_mtime != mtime:
                    if debug:
                        import datetime

                        print(f"  ❌ OUTDATED: External modification detected")
                        print(f"    File: {os.path.basename(p)}")
                        print(
                            f"    Recorded: {datetime.datetime.fromtimestamp(last_recorded.get(p)) if last_recorded.get(p) else 'N/A'}"  # type: ignore
                        )
                        print(
                            f"    Current:  {datetime.datetime.fromtimestamp(mtime) if mtime else 'N/A'}"  # type: ignore
                        )
                    return True

    if debug:
        print(f"  ✅ NOT OUTDATED\n")
    return False


def format_duration(d) -> str:
    """Format a timedelta into a human-readable string."""
    td = timedelta(seconds=d)
    hours = td.seconds // 3600
    minutes = (td.seconds % 3600) // 60
    seconds = td.seconds % 60
    return f"{hours:02d}h{minutes:02d}m{seconds:02d}s"
