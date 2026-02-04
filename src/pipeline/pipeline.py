# pipeline/pipeline.py

import os
import time
import inspect
from typing import Callable

from .utils import (
    abspath,
    format_duration,
    format_output_template,
    filter_func_args,
    get_mtime,
    is_outdated,
)

from .exceptions import (
    PipelineError,
    StepNotFoundError,
    DependencyError,
    ArgumentError,
)

from .logger import PipelineLogger


class Pipeline:
    def __init__(self, default_kwargs=None):
        self.steps = {}  # will store the steps of the pipeline
        self.default_kwargs = default_kwargs or {}
        self._current_args = {}  # temporarily store args for formatting
        self.logger = PipelineLogger(verbose=True, use_emoji=True)

    def summary(self):
        """Print a clean and readable summary of the pipeline structure."""
        from .printer import summary as _summary

        _summary(self)

    def dep_tree(self):
        """
        Print a box-drawn dependency tree for all registered steps.
        Always prints the full forest starting from steps that are not referenced
        as dependencies by any other step.
        """
        from .printer import dep_tree as _dep_tree

        _dep_tree(self)

    def add_step(self, name: str, func: Callable, output=None, deps=None):
        """Register a new step in the pipeline with its function, output, and dependencies.

        Adds a computational step to the pipeline by associating a unique name with
        a callable function, an optional output specification (file path template),
        and optional dependencies on other steps. Dependencies can be specified as
        simple step name strings or as dictionaries with additional arguments for
        dependency resolution. This method is the core mechanism for building the
        pipeline's dependency graph and execution order.

        Parameters
        ----------
        name : str
            Unique identifier for the pipeline step. Used to reference this step in
            dependency declarations and when running the pipeline. Must be unique
            across all registered steps
        func : Callable
            Function or method to execute when the step runs. Will be called with
            filtered keyword arguments matching its signature. Should return output
            file path(s) or None if outputs are specified via the output parameter
        output : str, dict, callable, or None, optional
            Output specification for the step. Can be a string template with
            {placeholder} syntax, a dictionary mapping keys to path templates, a
            callable that returns path(s) dynamically, or None if the step has no
            file outputs. Used for dependency tracking and staleness checks, by default None
        deps : list of str or dict, optional
            List of dependencies that must execute before this step. Each dependency
            can be a step name string or a dict with 'name' (str) and 'args' (dict)
            keys. The 'args' dict specifies additional arguments to pass when resolving
            that dependency's outputs, by default None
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

    def run(
        self,
        name,
        overwrite=False,
        cascade=False,
        _root_kwargs=None,
        _executed=None,
        _stack=None,
        **kwargs,
    ):
        """Execute a pipeline step with automatic dependency resolution and incremental builds.

        Core execution method that runs a named pipeline step and all its dependencies in
        the correct order. Implements intelligent incremental builds by checking if outputs
        exist and are up-to-date before executing. Supports forced recomputation with overwrite
        mode and cascading overwrites through dependency chains. Recursively resolves and
        executes dependencies, merges arguments from multiple sources, tracks execution state
        to prevent duplicates and cycles, and records output modification times for staleness
        detection in future runs.

        Parameters
        ----------
        name : str
            Name of the pipeline step to execute. Must be a registered step name from
            add_step(). This is the entry point for the execution tree
        overwrite : bool, optional
            Whether to force re-execution of this step even if its outputs exist and are
            up-to-date. Does not affect dependencies unless cascade=True, by default False
        cascade : bool, optional
            Whether to propagate the overwrite flag to all dependencies recursively. When
            True, forces recomputation of the entire dependency tree regardless of file
            staleness, by default False
        _root_kwargs : dict, optional
            Internal parameter. Top-level keyword arguments used for template resolution
            across the entire execution tree. Automatically initialized on first call,
            by default None
        _executed : set, optional
            Internal parameter. Set of step names already executed in this run to prevent
            duplicate execution. Automatically initialized on first call, by default None
        _stack : list, optional
            Internal parameter. Current recursion stack for cycle detection. Contains step
            names in the order they were called. Automatically initialized on first call,
            by default None
        **kwargs
            Additional keyword arguments passed to the step function and used for resolving
            output path templates. Merged with default_kwargs from Pipeline constructor.
            Common keys include region, energy, scenario, etc.

        Returns
        -------
        str, dict, or None
            Output file path(s) produced by the step. Returns a string for single-file
            outputs, a dict mapping keys to paths for multi-file outputs, or None if the
            step has no file outputs. Paths are absolute and normalized

        Raises
        ------
        DependencyError
            If a cyclic dependency is detected in the execution stack, forming an infinite
            loop that cannot be resolved
        StepNotFoundError
            If the requested step name is not registered in the pipeline via add_step()
        DependencyError
            If a dependency referenced by this step is not registered in the pipeline
        ArgumentError
            If required parameters for dependency argument formatting are missing from the
            provided kwargs or default_kwargs
        PipelineError
            If an exception occurs during step function execution. The original exception
            is chained for debugging
        ValueError
            If a step returns a dictionary with non-path values (not str, bytes, or PathLike).
            All dictionary values must be valid file paths
        """
        # start timer for the whole run
        start_complete = time.perf_counter()
        is_root_call = _root_kwargs is None
        if is_root_call:
            region = self.default_kwargs.get("short", "")
            self.logger.print_pipeline_start(name, region)
            self._any_executed = False  # track if any step actually runs
        if _root_kwargs is None:
            # merge default kwargs from constructor with passed kwargs
            _root_kwargs = {**self.default_kwargs, **kwargs}

        if _executed is None:
            _executed = set()
        if _stack is None:
            _stack = []

        if name in _stack:
            raise DependencyError(
                f"🚧 Cyclic dependency detected in pipeline: {' -> '.join(_stack + [name])}"
            )

        # if already executed earlier in this run, skip
        if name in _executed:
            self.logger.print_skip_executed(name)
            return

        if name not in self.steps:
            raise StepNotFoundError(f"🚧 Step '{name}' not found in the pipeline.")

        _stack.append(name)

        step = self.steps[name]
        self._current_args = {
            **(self.default_kwargs or {}),
            **_root_kwargs,
            **kwargs,
        }  # temporarily store args for formatting

        # Save current args for this specific step (will be used later for outdated check)
        # This is needed because running dependencies will overwrite self._current_args
        step_current_args = self._current_args.copy()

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
                        out = {k: abspath(v) for k, v in expected.items()}
                    elif isinstance(expected, list):
                        out = [abspath(v) for v in expected]
                    elif isinstance(expected, str):
                        out = abspath(expected)
                    else:
                        out = expected
                except KeyError:
                    # missing placeholders -> unresolved/dynamic: we can't check before running
                    out = None
                except Exception as e:
                    # any other error from expected helper -> treat as dynamic (safe)
                    # but try to use last_output if available
                    out = None
                    if self.logger.verbose:
                        print(
                            f"⚠️  Warning: Could not resolve output template for '{name}': {e}"
                        )
            else:
                # string/dict template: try to format using current args; if missing placeholders treat as dynamic
                try:
                    # Handle dict templates that might have callable values
                    if isinstance(output_template, dict):
                        owner = getattr(step["func"], "__self__", None)
                        formatted = {}
                        for k, v in output_template.items():
                            if callable(v):
                                # Call the lambda/function with owner and current_args
                                try:
                                    if owner is not None:
                                        formatted[k] = v(owner, **self._current_args)
                                    else:
                                        formatted[k] = v(**self._current_args)
                                except Exception:
                                    # If callable fails, skip this key
                                    formatted = None
                                    break
                            elif isinstance(v, str):
                                formatted[k] = v.format(**self._current_args)
                            else:
                                formatted[k] = v
                    else:
                        # Simple string template
                        formatted = format_output_template(
                            output_template, **self._current_args
                        )

                    if formatted is not None:
                        if isinstance(formatted, dict):
                            out = {k: abspath(v) for k, v in formatted.items()}
                        elif isinstance(formatted, list):
                            out = [abspath(v) for v in formatted]
                        else:
                            out = abspath(formatted) if formatted else None
                    else:
                        out = None
                except KeyError:
                    out = None

        # Only use last_output as fallback if there's no template (template is None)
        # If template exists but couldn't be resolved, keep out=None to force rebuild
        if out is None and output_template is None and "last_output" in step:
            out = step["last_output"]

        # run dependencies
        for dep in step["deps"]:
            dep_name = dep["name"]
            if dep_name not in self.steps:
                raise DependencyError(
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
                    raise ArgumentError(
                        f"🚧 Missing parameter '{missing_key}' for dependency '{dep['name']}' "
                        f"required by step '{name}'. Provide it when running the pipeline."
                    ) from e
            # merge: root + current + dep_args (dep_args should override earlier values)
            next_kwargs = {**_root_kwargs, **self._current_args, **dep_args}
            dep_func = self.steps[dep_name]["func"]
            dep_filtered = filter_func_args(dep_func, next_kwargs)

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
        # check if output is outdated (use saved args, not current self._current_args which may have been overwritten by deps)
        outdated = is_outdated(
            self,
            name,
            out,
            step["deps"],
            current_args=step_current_args,
            debug=False,
        )

        # format output for print (type-safe)
        if isinstance(out, dict):
            out_print = ", ".join(os.path.basename(v) for v in out.values())
        elif isinstance(out, (str, bytes, os.PathLike)):
            out_print = os.path.basename(out)
        else:
            out_print = ""

        # decide whether to run the step
        if not file_exists:
            self.logger.print_nofile(name)
        elif outdated and not overwrite:
            self.logger.print_outdated(name, out_print)
        elif overwrite and file_exists:
            self.logger.print_overwrite(name, out_print)
        elif file_exists and not overwrite and not outdated:
            self.logger.print_exists(name, out_print)
            _stack.pop()
            _executed.add(name)
            if is_root_call and not getattr(self, "_any_executed", False):
                self.logger.print_all_exist()
                self.logger.print_pipeline_end()
            return
        else:
            self.logger.print_run_step(name)

        # execute the step function
        filtered_kwargs = filter_func_args(
            step["func"], {**_root_kwargs, **kwargs}
        )  # filter kwargs for accepted parameters
        start = time.perf_counter()
        try:
            result = step["func"](**filtered_kwargs)
        except Exception as e:
            raise PipelineError(f"🚨Error executing step '{name}': {e}") from e
        if not result and out and os.path.exists(out):  # type: ignore
            result = out
        duration = time.perf_counter() - start
        # format duration using timedelta and print as 00h00m00s
        timestr = format_duration(duration)
        # determine actual output path: prefer returned path, otherwise the formatted template if exists
        actual_out = None
        if isinstance(result, dict):
            normalized = {}
            for k, v in result.items():
                if not isinstance(v, (str, bytes, os.PathLike)):
                    raise ValueError(
                        f"Invalid output value for key '{k}' in step '{name}': must be a path string"
                    )
                normalized[k] = os.path.abspath(v)
            self.steps[name]["last_output"] = normalized
            actual_out = normalized
            # record mtimes to detect external changes
            self.steps[name]["_last_output_mtimes"] = {
                p: get_mtime(p) for p in normalized.values()
            }
        elif isinstance(result, str):
            actual_out = os.path.abspath(result)
            self.steps[name]["last_output"] = actual_out
            self.steps[name]["_last_output_mtimes"] = {
                actual_out: get_mtime(actual_out)
            }
        elif out and os.path.exists(out):  # type: ignore
            actual_out = os.path.abspath(out)  # type: ignore
            self.steps[name]["last_output"] = actual_out
            self.steps[name]["_last_output_mtimes"] = {
                actual_out: get_mtime(actual_out)
            }

        try:
            used_kwargs_str = repr(filtered_kwargs)
        except Exception:
            used_kwargs_str = str({k: "<unrepr>" for k in filtered_kwargs.keys()})
        self.logger.print_step_complete(name, out_print, timestr, used_kwargs_str)
        self._any_executed = True  # mark that at least one step executed
        time.sleep(0.2)

        _stack.pop()
        _executed.add(name)

        # print total time only for the top-level run invocation
        if is_root_call:
            duration_complete = time.perf_counter() - start_complete
            timestr_c = format_duration(duration_complete)

            self.logger.print_totaltime(name, timestr_c)

            self.logger.print_pipeline_end()

        return actual_out or out
