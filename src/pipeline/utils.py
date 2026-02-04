# pipeline/utils.py

from datetime import timedelta
import inspect
import os

from .exceptions import ArgumentError


def abspath(path: str) -> str:
    """Convert path to absolute path with variable and user expansion.

    Normalizes a file path by expanding user home directory symbols (~),
    expanding environment variables, and converting to an absolute path.
    This ensures consistent path handling across different environments and
    user configurations. Used throughout the pipeline system to resolve
    file paths reliably.

    Parameters
    ----------
    path : str
        Path string that may contain user home symbols (~), environment
        variables (e.g., $HOME, %USERPROFILE%), or relative path components

    Returns
    -------
    str
        Fully expanded absolute path string with all variables and user
        symbols resolved, normalized to the operating system's path format
    """
    return os.path.abspath(os.path.expandvars(os.path.expanduser(path)))


def format_output_template(template, **kwargs):
    """Format output template strings with keyword arguments for pipeline path resolution.

    Processes output path templates by substituting placeholders with provided keyword
    arguments using Python's str.format() syntax. Handles both simple string templates
    and dictionary templates containing multiple output paths. Callable values in
    dictionary templates are preserved without formatting for later resolution. Used
    throughout the pipeline system to dynamically generate output file paths based on
    runtime parameters like region, energy type, and scenario.

    Parameters
    ----------
    template : str, dict, or None
        Template to format. Can be a string with {placeholder} syntax, a dictionary
        with string values containing placeholders, or None. Dictionary values that
        are callable are preserved without formatting
    **kwargs
        Keyword arguments used to substitute placeholders in the template string(s).
        Common keys include region, energy, scenario, etc.

    Returns
    -------
    str, dict, or None
        Formatted output matching the template structure. Returns None if template is
        None, a formatted string if template is a string, or a dictionary with formatted
        string values if template is a dict (callables preserved as-is)

    Raises
    ------
    TypeError
        If template is not a string, dictionary, or None. Only these types are supported
        for pipeline output templates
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
    """Filter keyword arguments to match function signature and validate required parameters.

    Inspects a function's signature to determine which keyword arguments it accepts,
    filters the provided kwargs dictionary to include only valid parameters, and
    validates that all required parameters (those without default values) are present.
    Used by the pipeline system to safely pass runtime arguments to pipeline step
    functions without causing unexpected keyword argument errors. Automatically handles
    bound methods by ignoring the 'self' parameter.

    Parameters
    ----------
    func : callable
        Function or method whose signature will be inspected. Can be a regular function,
        bound method, or any callable with inspectable parameters
    kwargs : dict
        Dictionary of keyword arguments to filter. Keys are parameter names, values are
        the arguments to pass to the function

    Returns
    -------
    dict
        Filtered dictionary containing only the keyword arguments that match the function's
        accepted parameters. Keys are parameter names that exist in the function signature

    Raises
    ------
    ArgumentError
        If any required arguments (parameters without default values) are missing from
        the filtered kwargs. The error message lists all missing required parameter names
    """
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
    """Get the modification time of a file as a Unix timestamp.

    Safely retrieves the last modification time of a file if it exists on the
    filesystem. Returns None for non-existent files instead of raising an exception,
    making it convenient for checking file timestamps during dependency tracking.
    Used by the pipeline system to compare file modification times for determining
    whether outputs are outdated and need rebuilding.

    Parameters
    ----------
    path : str or PathLike
        File path to check for modification time. Can be an absolute or relative
        path, string or PathLike object

    Returns
    -------
    float | None
        Unix timestamp (seconds since epoch) of the file's last modification if
        the file exists, or None if the file does not exist or cannot be accessed
    """
    return os.path.getmtime(path) if os.path.exists(path) else None


def is_outdated(pipeline, step_name, output, deps, current_args=None, debug=False):
    """Determine if pipeline step outputs are outdated and need regeneration.

    Core dependency tracking function that checks whether a pipeline step's outputs
    are outdated by evaluating three conditions: (1) any output file is missing,
    (2) any output file is older than its dependencies, or (3) any output file has
    been externally modified since the last pipeline run. Resolves output templates
    using current arguments, compares modification times across dependency chains,
    and maintains a record of expected file states. Used by the pipeline system to
    implement intelligent incremental builds and skip unnecessary recomputation.

    Parameters
    ----------
    pipeline : Pipeline
        Pipeline instance containing step metadata, output records, and dependency
        information needed for staleness checking
    step_name : str
        Name of the pipeline step being checked. Used to look up step metadata,
        output specifications, and recorded modification times
    output : str, dict, or PathLike
        Output specification for the current step. Can be a single file path string,
        a dictionary mapping keys to paths, or a PathLike object
    deps : list of dict
        List of dependency specifications. Each dict contains 'name' (str) for the
        dependency step name, and optionally 'args' (dict) for dependency-specific
        arguments used during output template resolution
    current_args : dict, optional
        Arguments for the current run used to resolve output path templates with
        placeholders (e.g., {region}, {energy}). If None, uses pipeline._current_args,
        by default None
    debug : bool, optional
        Whether to print detailed diagnostic information showing output paths,
        modification times, dependency comparisons, and staleness decisions,
        by default False

    Returns
    -------
    bool
        True if outputs are outdated and the step should be re-executed, False if
        outputs are up-to-date and the step can be skipped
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
    """Format duration in seconds to human-readable HH:MM:SS string.

    Converts a numeric duration value (in seconds) into a zero-padded time string
    with hours, minutes, and seconds separated by 'h', 'm', and 's' suffixes. Used
    by the pipeline system to display execution times for pipeline steps in a
    consistent, human-readable format. The output format is always HHhMMmSSs
    (e.g., "02h15m43s" for 2 hours, 15 minutes, 43 seconds).

    Parameters
    ----------
    d : int or float
        Duration in seconds to format. Can be an integer or float representing
        elapsed time from timing measurements (e.g., time.time() differences)

    Returns
    -------
    str
        Formatted duration string in HHhMMmSSs format with zero-padded components.
        For example: "00h00m05s" for 5 seconds, "01h23m45s" for 5025 seconds
    """
    td = timedelta(seconds=d)
    hours = td.seconds // 3600
    minutes = (td.seconds % 3600) // 60
    seconds = td.seconds % 60
    return f"{hours:02d}h{minutes:02d}m{seconds:02d}s"
