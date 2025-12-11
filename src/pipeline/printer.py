# pipeline/printer.py

import os


def summary(pipeline):
    """Print a clean and readable summary of the pipeline structure."""
    print("\n🧾 Pipeline summary:")
    for name, s in pipeline.steps.items():
        deps = [d["name"] for d in s["deps"]]
        dep_str = ", ".join(deps) if deps else "none"

        out_val = s.get("output")

        # If output is a callable, print a readable identifier (prefer bound method or qualname)
        if callable(out_val):
            # bound method -> show Class.method
            if hasattr(out_val, "__self__") and hasattr(out_val, "__func__"):
                callable_name = (
                    f"{out_val.__self__.__class__.__name__}.{out_val.__func__.__name__}"
                )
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
                out_repr = ", ".join(f"{k}: {os.path.basename(v)}" for k, v in items)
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


def dep_tree(pipeline) -> None:
    """
    Print a box-drawn dependency tree for all registered steps.
    Always prints the full forest starting from steps that are not referenced
    as dependencies by any other step.
    """
    deps_map = {
        name: [d.get("name") for d in s.get("deps", []) if d.get("name")]
        for name, s in pipeline.steps.items()
    }

    # find roots (steps not referenced by any other step)
    all_steps = set(pipeline.steps.keys())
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
                + (f"{child} (missing)" if child not in pipeline.steps else child)
            )
            if child in visited:
                # cycle indicator
                print(prefix + ("    " if last else "│   ") + "↺ cycle")
            elif child in pipeline.steps:
                new_prefix = prefix + ("    " if last else "│   ")
                _walk(child, new_prefix, visited | {child})

    print("\n🪜 Pipeline dependency tree:\n")
    for ri, root in enumerate(roots):
        print(root)
        _walk(root, "", {root})
        if ri != len(roots) - 1:
            print()
    print()
