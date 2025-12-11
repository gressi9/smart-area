# pipeline/decorators.py

from typing import Callable, Optional


def pipeline_step(
    output: Optional[str | dict | Callable] = None,
    deps: Optional[list[str | dict]] = None,
):
    """
    Decorator for marking functions as pipeline steps.

    Parameters:
        output (str | dict | Callable, optional): Output file pattern (may contain placeholders like {short} or {energy}),
            or a dict of output patterns, or a callable that returns output paths.
        deps (list[str | dict], optional): List of dependencies, e.g.
            ["other_step"] or [{"name": "other_step", "args": {"param": "value"}}].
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
