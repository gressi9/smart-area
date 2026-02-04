# pipeline/decorators.py

from typing import Callable, Optional


def pipeline_step(
    output: Optional[str | dict | Callable] = None,
    deps: Optional[list[str | dict]] = None,
):
    """Decorator to mark a method as a pipeline step with output paths and dependencies.

    Attaches metadata to the decorated function enabling automatic pipeline registration.
    The decorated method becomes discoverable by register_pipeline_steps() and can be
    executed through Pipeline.run() with automatic dependency resolution, incremental
    builds, and output tracking.

    Parameters
    ----------
    output : Optional[str | dict | Callable], optional
        Output path specification for the pipeline step. Can be a string template with
        {placeholders}, a dict mapping output names to path templates, or a callable
        returning output paths. Templates are resolved using Pipeline's default_kwargs
        and step-specific arguments. By default None (no output tracking).
    deps : Optional[list[str | dict]], optional
        List of dependency step names that must execute before this step. Each entry
        can be a string (dependency name) or dict with "name" and "args" keys for
        passing specific arguments to the dependency. Module-local dependencies are
        automatically prefixed during registration. By default None (no dependencies).

    Returns
    -------
    Callable
        Decorator function that marks the input function as a pipeline step.

    Raises
    ------
    TypeError
        If deps contains items that are neither str nor dict.
    """

    def decorator(func):
        func._is_pipeline_step = True
        func._pipeline_output = output

        # Normalize deps to a list of dict entries: {"name": ..., "args": ...}
        if deps is None:
            func._pipeline_deps = []
        else:
            norm = []
            items = deps if isinstance(deps, (list, tuple)) else [deps]
            for d in items:
                if isinstance(d, str):
                    norm.append({"name": d, "args": None})
                elif isinstance(d, dict):
                    norm.append({"name": d.get("name"), "args": d.get("args")})
                else:
                    raise TypeError("deps items must be str or dict")
            func._pipeline_deps = norm

        return func

    return decorator
