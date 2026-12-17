"""Trace changes in a local Python project to potentially affected tests."""

import argparse
import ast
import json
import os
from collections import defaultdict, deque
from dataclasses import dataclass
from importlib.util import resolve_name
from pathlib import Path


@dataclass
class Module:
    path: Path
    tree: ast.Module


def load_modules(root):
    if not root.is_dir():
        raise ValueError(f"Expected a source directory: {root}")
    modules = {}
    for directory, subdirectories, files in os.walk(root):
        subdirectories[:] = [
            name for name in subdirectories
            if not name.startswith(".") and name != "__pycache__"
        ]
        for filename in sorted(files):
            path = Path(directory) / filename
            if path.suffix != ".py" or path.is_symlink():
                continue
            relative = path.relative_to(root)
            parts = relative.with_suffix("").parts
            if filename == "__init__.py":
                parts = parts[:-1]
            if not parts or not all(part.isidentifier() for part in parts):
                continue
            name = ".".join(parts)
            if name in modules:
                raise ValueError(f"Multiple files resolve to module {name!r} in {root}")
            modules[name] = Module(relative, ast.parse(path.read_bytes(), filename=str(relative)))
    return modules


def import_references(module, name):
    package = name if module.path.name == "__init__.py" else name.rpartition(".")[0]
    for node in ast.walk(module.tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                try:
                    base = resolve_name("." * node.level + base, package)
                except ImportError:
                    continue
            yield base
            for alias in node.names:
                if alias.name != "*":
                    yield f"{base}.{alias.name}"


def reverse_imports(modules):
    importers = defaultdict(set)
    for name, module in modules.items():
        for reference in import_references(module, name):
            while reference:
                if reference in modules and reference != name:
                    importers[reference].add(name)
                reference = reference.rpartition(".")[0]
    return importers


def changes_between(before, after):
    changes = {}
    for name in sorted(before.keys() | after.keys()):
        old = before.get(name)
        new = after.get(name)
        if old is None:
            changes[name] = "added"
        elif new is None:
            changes[name] = "deleted"
        elif old.path != new.path or ast.dump(old.tree) != ast.dump(new.tree):
            changes[name] = "modified"
    return changes


def trace_importers(changes, importers):
    paths = {name: [name] for name in changes}
    pending = deque(changes)
    while pending:
        dependency = pending.popleft()
        for importer in sorted(importers.get(dependency, ())):
            if importer not in paths:
                paths[importer] = [importer, *paths[dependency]]
                pending.append(importer)
    return paths


def dynamic_imports(modules):
    for name, module in sorted(modules.items()):
        for node in ast.walk(module.tree):
            if not isinstance(node, ast.Call):
                continue
            function = node.func
            if (isinstance(function, ast.Name) and function.id == "__import__") or (
                isinstance(function, ast.Attribute) and function.attr == "import_module"
            ):
                yield {"module": name, "file": module.path.as_posix(), "line": node.lineno}


def analyze(before_path, after_path):
    before = load_modules(before_path)
    after = load_modules(after_path)
    changes = changes_between(before, after)
    importers = reverse_imports(before)
    for dependency, dependents in reverse_imports(after).items():
        importers[dependency].update(dependents)
    paths = trace_importers(changes, importers)
    affected = []
    tests = []
    for name, chain in sorted(paths.items()):
        if name not in after:
            continue
        path = after[name].path
        entry = {"module": name, "file": path.as_posix(), "dependency_path": chain}
        if path.name.startswith("test_") or path.name.endswith("_test.py"):
            tests.append(entry)
        else:
            affected.append(entry)
    return {
        "changed_modules": changes,
        "affected_modules": affected,
        "affected_tests": tests,
        "dynamic_import_sites": list(dynamic_imports(after)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        result = analyze(args.before, args.after)
    except (OSError, ValueError, SyntaxError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
