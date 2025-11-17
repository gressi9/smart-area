# pipeline.py

import os
import time
from datetime import timedelta
import inspect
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


class Pipeline:
    def __init__(self, default_kwargs=None):
        self.steps = {}  # will store the steps of the pipeline
        self.default_kwargs = default_kwargs or {}
        self._current_args = {}  # temporarily store args for formatting

    def _abspath(self, path: str) -> str:
        """Expand and normalize paths (~, $VARS, etc.)."""
        return os.path.abspath(os.path.expandvars(os.path.expanduser(path)))

    def _format_output_template(self, template, **kwargs):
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

    def add_step(self, name: str, func: Callable, output=None, deps=None):
        """Register one step in the pipeline.
        Parameters:
            name (str): Name of the step.
            func (Callable): The function to execute for this step.
            output (str, optional): The output file for this step. Can contain placeholders, which will be filled with keyword arguments passed at runtime.
            deps (list, optional): List of dictionaries of dependent functions and their arguments. Structure: {"name": "stepname", "args": {...}}.
        """
        formatted_deps = []
        if deps:
            for dep in deps:
                if isinstance(dep, str):
                    formatted_deps.append(
                        {"name": dep, "args": None}
                    )  # format deps to dict if only string given
                elif isinstance(dep, dict):
                    formatted_deps.append(dep)
                else:
                    formatted_deps.append(dep)

        self.steps[name] = {
            "func": func,
            "output": output,  # can be str or dict
            "deps": formatted_deps,
        }

    def _filter_func_args(self, func, kwargs):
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
            raise TypeError(
                f"Missing required arguments for '{getattr(func, '__name__', str(func))}': {', '.join(missing)}"
            )

        return filtered

    def _get_mtime(self, path) -> float | None:
        """Get the modification time of a file, or None if it doesn't exist."""
        return os.path.getmtime(path) if os.path.exists(path) else None

    def _is_outdated(self, step_name, output, deps):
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
            last = self.steps.get(step_name, {}).get("last_output")
            out_paths = _collect_paths(last)
        if not out_paths:
            return False

        # If any output missing → outdated
        if not all(os.path.exists(p) for p in out_paths):
            return True

        # Get output mtimes
        output_mtimes = [
            self._get_mtime(p) for p in out_paths if self._get_mtime(p) is not None
        ]
        if not output_mtimes:
            return False

        # Check dependencies
        for dep in deps:
            dep_name = dep["name"]
            dep_paths = _collect_paths(self.steps.get(dep_name, {}).get("last_output"))
            dep_out_template = self.steps.get(dep_name, {}).get("output")
            if not dep_paths and dep_out_template:
                try:
                    # handle callable templates (bound method or function)
                    if callable(dep_out_template):
                        owner = getattr(self.steps[dep_name]["func"], "__self__", None)
                        try:
                            dep_out = (
                                dep_out_template(owner, **self._current_args)
                                if owner is not None
                                else dep_out_template(**self._current_args)
                            )
                        except Exception:
                            dep_out = None
                    else:
                        # string/dict templates
                        dep_out = self._format_output_template(
                            dep_out_template, **self._current_args
                        )
                    dep_paths = _collect_paths(dep_out) if dep_out is not None else []
                except Exception:
                    dep_paths = []

            if not dep_paths:
                continue

            dep_paths_exist = [p for p in dep_paths if os.path.exists(p)]
            if not dep_paths_exist:
                continue

            dep_mtimes = [
                self._get_mtime(p)
                for p in dep_paths_exist
                if self._get_mtime(p) is not None
            ]
            if not dep_mtimes:
                continue

            # Any dependency newer than any output → outdated
            for out_m in output_mtimes:
                for dep_m in dep_mtimes:
                    if dep_m > out_m:  # type: ignore
                        return True

        # Check external modification: compare current mtimes to last recorded
        last_recorded = self.steps.get(step_name, {}).get("_last_output_mtimes")
        if last_recorded:
            for p in out_paths:
                if os.path.exists(p):
                    mtime = self._get_mtime(p)
                    if last_recorded.get(p) != mtime:
                        return True

        return False

    def run(
        self,
        name,
        overwrite=False,
        cascade=False,
        dry_run=False,
        _root_kwargs=None,
        _executed=None,
        _stack=None,
        **kwargs,
    ):
        """
        Run a step in the pipeline.

        Parameters:
            name (str): Name of the step to run.
            overwrite (bool): Whether to overwrite this step’s file.
            cascade (bool): Whether to also overwrite all dependent files recursively.
            _root_kwargs (dict, internal): top-level kwargs used to fill templates across the whole run.
            _executed (set, internal): steps already completed in this run (avoid duplicates)
            _stack (list, internal): current recursion stack (detect cycles)
            **kwargs: Additional keyword arguments to pass to the step function for dependencies.
        """
        # start timer for the whole run
        start_complete = time.perf_counter()
        is_root_call = _root_kwargs is None
        if is_root_call:
            print(f"🚀 Starting pipeline execution for {name}...\n")
            self._any_executed = False  # track if any step actually runs
        if _root_kwargs is None:
            # merge default kwargs from constructor with passed kwargs
            _root_kwargs = {**self.default_kwargs, **kwargs}

        if _executed is None:
            _executed = set()
        if _stack is None:
            _stack = []

        if name in _stack:
            raise RuntimeError(
                f"🚧 Cyclic dependency detected in pipeline: {' -> '.join(_stack + [name])}"
            )

        # if already executed earlier in this run, skip
        if name in _executed:
            print(f"Skipping already executed step '{name}'")
            return

        if name not in self.steps:
            raise ValueError(f"🚧 Step '{name}' not found in the pipeline.")

        _stack.append(name)

        step = self.steps[name]
        self._current_args = {
            **(self.default_kwargs or {}),
            **_root_kwargs,
            **kwargs,
        }  # temporarily store args for formatting

        # build output name dynamically (supports str or dict)
        # try to get concrete expected output BEFORE running the step.
        # if step["output"] is a callable, call it with the bound instance (if available).
        out = None
        output_template = step.get("output")
        if output_template is not None:
            if callable(output_template):
                try:
                    owner = getattr(step["func"], "__self__", None)
                    if owner is not None:
                        expected = output_template(owner, **self._current_args)
                    else:
                        expected = output_template(**self._current_args)
                    # normalize to absolute paths / list / dict
                    if isinstance(expected, dict):
                        out = {k: self._abspath(v) for k, v in expected.items()}
                    elif isinstance(expected, list):
                        out = [self._abspath(v) for v in expected]
                    elif isinstance(expected, str):
                        out = self._abspath(expected)
                    else:
                        out = expected
                except KeyError:
                    # missing placeholders -> unresolved/dynamic: we can't check before running
                    out = None
                except Exception:
                    # any other error from expected helper -> treat as dynamic (safe)
                    out = None
            else:
                # string/dict template: try to format using current args; if missing placeholders treat as dynamic
                try:
                    formatted = self._format_output_template(
                        output_template, **self._current_args
                    )
                    if isinstance(formatted, dict):
                        out = {k: self._abspath(v) for k, v in formatted.items()}
                    elif isinstance(formatted, list):
                        out = [self._abspath(v) for v in formatted]
                    else:
                        out = self._abspath(formatted) if formatted else None
                except KeyError:
                    out = None

        # run dependencies
        for dep in step["deps"]:
            dep_name = dep["name"]
            if dep_name not in self.steps:
                raise ValueError(
                    f"🚧 Dependency '{dep_name}' for step '{name}' is not registered in the pipeline."
                )
            dep_args = {}
            if dep["args"]:
                try:
                    dep_args = {
                        k: v.format(**self._current_args) if isinstance(v, str) else v
                        for k, v in dep["args"].items()
                    }
                except KeyError as e:
                    missing_key = e.args[0] if e.args else str(e)
                    raise ValueError(
                        f"🚧 Missing parameter '{missing_key}' for dependency '{dep['name']}' "
                        f"required by step '{name}'. Provide it when running the pipeline."
                    ) from e
            # merge: root + current + dep_args (dep_args should override earlier values)
            next_kwargs = {**_root_kwargs, **self._current_args, **dep_args}
            dep_func = self.steps[dep_name]["func"]
            dep_filtered = self._filter_func_args(dep_func, next_kwargs)

            sig = inspect.signature(dep_func)
            for param in sig.parameters:
                if (
                    param not in dep_filtered
                    and param in self._current_args
                    and param != "self"
                ):
                    dep_filtered[param] = self._current_args[param]

            # run dependency with merged arguments
            self.run(
                dep_name,
                overwrite=cascade,
                cascade=cascade,
                dry_run=dry_run,
                _root_kwargs=_root_kwargs,
                _executed=_executed,
                _stack=_stack.copy(),
                **dep_filtered,
            )

        # check if output exists
        if isinstance(out, dict):
            file_exists = all(os.path.exists(v) for v in out.values())
        else:
            file_exists = out and os.path.exists(out)  # type: ignore
        # check if output is outdated
        outdated = self._is_outdated(name, out, step["deps"])

        # format output for print (type-safe)
        if isinstance(out, dict):
            out_print = ", ".join(os.path.basename(v) for v in out.values())
        elif isinstance(out, (str, bytes, os.PathLike)):
            out_print = os.path.basename(out)
        else:
            out_print = ""

        # decide whether to run the step
        if not file_exists:
            print(f"📑 Output for step '{name}' does not exist. Running step...")
        elif outdated and not overwrite:
            print(
                f"⚠️ Output for step '{name}' at '{out_print}' is outdated (dependency newer). Rebuilding..."
            )
        elif overwrite and file_exists:
            print(
                f"🔄 Overwriting existing output for step '{name}' at '{out_print}'..."
            )
        elif file_exists and not overwrite and not outdated:
            print(
                f"🆗 Output for step '{name}' already exists at '{out_print}'. Skipping execution."
            )
            _stack.pop()
            _executed.add(name)
            if is_root_call and not getattr(self, "_any_executed", False):
                print("\nℹ️ All outputs already exist. Nothing to execute.")
                print("\n🏁 Pipeline execution completed.")
            return
        else:
            print(f"▶️ Running step '{name}'...")

        if dry_run:
            print(f"[Dry-run] Would execute step '{name}' -> {out_print}")
            _stack.pop()
            _executed.add(name)
            return

        # execute the step function
        filtered_kwargs = self._filter_func_args(
            step["func"], {**_root_kwargs, **kwargs}
        )  # filter kwargs for accepted parameters
        start = time.perf_counter()
        try:
            result = step["func"](**filtered_kwargs)
        except Exception as e:
            raise RuntimeError(f"🚨Error executing step '{name}': {e}") from e
        if not result and out and os.path.exists(out):  # type: ignore
            result = out
        duration = time.perf_counter() - start
        # format duration using timedelta and print as 00h00m00s
        td = timedelta(seconds=duration)
        hours = td.days * 24 + (td.seconds // 3600)
        minutes = (td.seconds % 3600) // 60
        seconds = td.seconds % 60
        timestr = f"{hours:02d}h{minutes:02d}m{seconds:02d}s"
        # determine actual output path: prefer returned path, otherwise the formatted template if exists
        actual_out = None
        if isinstance(result, dict):
            normalized = {}
            for k, v in result.items():
                if not isinstance(v, (str, bytes, os.PathLike)):
                    raise RuntimeError(
                        f"Invalid output value for key '{k}' in step '{name}': must be a path string"
                    )
                normalized[k] = os.path.abspath(v)
            self.steps[name]["last_output"] = normalized
            actual_out = normalized
            # record mtimes to detect external changes
            self.steps[name]["_last_output_mtimes"] = {
                p: self._get_mtime(p) for p in normalized.values()
            }
        elif isinstance(result, str):
            actual_out = os.path.abspath(result)
            self.steps[name]["last_output"] = actual_out
            self.steps[name]["_last_output_mtimes"] = {
                actual_out: self._get_mtime(actual_out)
            }
        elif out and os.path.exists(out):  # type: ignore
            actual_out = os.path.abspath(out)  # type: ignore
            self.steps[name]["last_output"] = actual_out
            self.steps[name]["_last_output_mtimes"] = {
                actual_out: (
                    self._get_mtime(actual_out) if isinstance(out, str) else None
                )
            }

        try:
            used_kwargs_str = repr(filtered_kwargs)
        except Exception:
            used_kwargs_str = str({k: "<unrepr>" for k in filtered_kwargs.keys()})
        print(
            f"✅ Step '{name}' completed and file '{out_print}' with parameters {used_kwargs_str} created. ({timestr})"
        )
        self._any_executed = True  # mark that at least one step executed
        time.sleep(0.2)

        _stack.pop()
        _executed.add(name)

        # print total time only for the top-level run invocation
        if is_root_call:
            duration_complete = time.perf_counter() - start_complete
            td_complete = timedelta(seconds=duration_complete)
            hours_c = td_complete.days * 24 + (td_complete.seconds // 3600)
            minutes_c = (td_complete.seconds % 3600) // 60
            seconds_c = td_complete.seconds % 60
            timestr_c = f"{hours_c:02d}h{minutes_c:02d}m{seconds_c:02d}s"

            print(f"\n⏱️ Total time for step '{name}': {timestr_c}")

            print("\n🏁 Pipeline execution completed.")

        return actual_out or out

    def summary(self):
        """Print a clean and readable summary of the pipeline structure."""
        print("\n🧾 Pipeline summary:")
        for name, s in self.steps.items():
            deps = [d["name"] for d in s["deps"]]
            dep_str = ", ".join(deps) if deps else "none"

            out_val = s.get("output")

            # If output is a callable, print a readable identifier (prefer bound method or qualname)
            if callable(out_val):
                # bound method -> show Class.method
                if hasattr(out_val, "__self__") and hasattr(out_val, "__func__"):
                    callable_name = f"{out_val.__self__.__class__.__name__}.{out_val.__func__.__name__}"
                else:
                    # prefer qualname (module.Class.func or func) then fallback to name/repr
                    callable_name = (
                        getattr(out_val, "__qualname__", None)
                        or getattr(out_val, "__name__", None)
                        or repr(out_val)
                    )
                out_repr = f"<callable:{callable_name}>"
            elif isinstance(out_val, dict):
                items = list(out_val.items())
                if len(items) <= 3:
                    out_repr = ", ".join(
                        f"{k}: {os.path.basename(v)}" for k, v in items
                    )
                else:
                    out_repr = f"multiple outputs ({len(items)})"
            else:
                out_str = out_val or "(no output or dynamic output)"
                try:
                    out_repr = os.path.basename(out_str)
                except Exception:
                    out_repr = str(out_str)

            print(f"  • {name:15s} → {out_repr}")
            print(f"      ↳ depends on: {dep_str}\n")

        print()

    def dep_tree(self) -> None:
        """
        Print a box-drawn dependency tree for all registered steps.
        Always prints the full forest starting from steps that are not referenced
        as dependencies by any other step.
        """
        deps_map = {
            name: [d.get("name") for d in s.get("deps", []) if d.get("name")]
            for name, s in self.steps.items()
        }

        # find roots (steps not referenced by any other step)
        all_steps = set(self.steps.keys())
        referenced = {d for deps in deps_map.values() for d in deps if d}
        roots = sorted(all_steps - referenced) or sorted(all_steps)

        def _walk(node: str, prefix: str, visited: set):
            children = deps_map.get(node, [])
            for i, child in enumerate(children):
                last = i == (len(children) - 1)
                branch = "└── " if last else "├── "
                print(
                    prefix
                    + branch
                    + (f"{child} (missing)" if child not in self.steps else child)
                )
                if child in visited:
                    # cycle indicator
                    print(prefix + ("    " if last else "│   ") + "↺ cycle")
                elif child in self.steps:
                    new_prefix = prefix + ("    " if last else "│   ")
                    _walk(child, new_prefix, visited | {child})

        print("\n🪜 Pipeline dependency tree:\n")
        for ri, root in enumerate(roots):
            print(root)
            _walk(root, "", {root})
            if ri != len(roots) - 1:
                print()
        print()
