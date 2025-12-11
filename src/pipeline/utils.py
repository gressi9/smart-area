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
        return {k: v.format(**kwargs) for k, v in template.items()}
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


def is_outdated(pipeline, step_name, output, deps):
    """
    Check if the output is outdated:
    - any output file missing → outdated
    - any output file older than any dependency → outdated
    - any output file externally modified → outdated
    """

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

    # Check dependencies
    for dep in deps:
        dep_name = dep["name"]
        dep_paths = _collect_paths(pipeline.steps.get(dep_name, {}).get("last_output"))
        dep_out_template = pipeline.steps.get(dep_name, {}).get("output")
        if not dep_paths and dep_out_template:
            try:
                # handle callable templates (bound method or function)
                if callable(dep_out_template):
                    owner = getattr(pipeline.steps[dep_name]["func"], "__self__", None)
                    try:
                        dep_out = (
                            dep_out_template(owner, **pipeline._current_args)
                            if owner is not None
                            else dep_out_template(**pipeline._current_args)
                        )
                    except Exception:
                        dep_out = None
                else:
                    # string/dict templates
                    dep_out = format_output_template(
                        dep_out_template, **pipeline._current_args
                    )
                dep_paths = _collect_paths(dep_out) if dep_out is not None else []
            except Exception:
                dep_paths = []

        if not dep_paths:
            continue

        dep_paths_exist = [p for p in dep_paths if os.path.exists(p)]
        if not dep_paths_exist:
            continue

        dep_mtimes = [get_mtime(p) for p in dep_paths_exist if get_mtime(p) is not None]
        if not dep_mtimes:
            continue

        # Any dependency newer than any output → outdated
        for out_m in output_mtimes:
            for dep_m in dep_mtimes:
                if dep_m > out_m:  # type: ignore
                    return True

    # Check external modification: compare current mtimes to last recorded
    last_recorded = pipeline.steps.get(step_name, {}).get("_last_output_mtimes")
    if last_recorded:
        for p in out_paths:
            if os.path.exists(p):
                mtime = get_mtime(p)
                if last_recorded.get(p) != mtime:
                    return True

    return False


def format_duration(d) -> str:
    """Format a timedelta into a human-readable string."""
    td = timedelta(seconds=d)
    hours = td.seconds // 3600
    minutes = (td.seconds % 3600) // 60
    seconds = td.seconds % 60
    return f"{hours:02d}h{minutes:02d}m{seconds:02d}s"
