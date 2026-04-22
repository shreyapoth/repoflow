"""Import indexing for project-local resolution."""

from __future__ import annotations

import ast
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ImportBinding:
    """Represents a single imported name within a module."""

    binding: str
    kind: str  # "import" | "from"
    raw: str
    resolved_module: str | None
    is_project: bool


def _module_name_for_path(path: Path, *, project_root: Path) -> str:
    rel = path.resolve().relative_to(project_root.resolve())
    parts = list(rel.parts)
    if len(parts) > 1 and parts[0] == "src":
        # Treat ``src/`` as a packaging source root so module names match imports.
        parts = parts[1:]
    if parts[-1] == "__init__.py":
        return ".".join(parts[:-1])
    parts[-1] = Path(parts[-1]).stem
    return ".".join(parts)


def _project_modules(paths: list[Path], *, project_root: Path) -> set[str]:
    return {_module_name_for_path(path, project_root=project_root) for path in paths}


def infer_project_roots(paths: Iterable[Path], *, project_root: Path) -> set[str]:
    """
    Top-level namespace segments under ``project_root`` for :class:`~repoflow.resolver.Resolver`.

    Example: ``sample_pkg/mod.py`` → ``sample_pkg``.
    """
    root = project_root.resolve()
    tops: set[str] = set()
    for path in paths:
        mn = _module_name_for_path(path, project_root=root)
        tops.add(mn.split(".", maxsplit=1)[0])
    return tops


def _resolve_relative_base(module_name: str, import_node: ast.ImportFrom) -> str | None:
    current_parts = module_name.split(".")
    current_package = current_parts if module_name.endswith("__init__") else current_parts[:-1]

    if import_node.level < 0:
        return None

    up_count = max(import_node.level - 1, 0)
    if up_count > len(current_package):
        return None

    base_parts = current_package[: len(current_package) - up_count]
    if import_node.module:
        base_parts = [*base_parts, *import_node.module.split(".")]
    return ".".join(base_parts) if base_parts else None



def build_import_index(
    trees: dict[Path, ast.AST], *, project_root: Path
) -> dict[str, dict[str, ImportBinding]]:
    """Build a per-module import binding map with project-local resolution."""
    project_root = project_root.resolve()

    modules_by_path: dict[Path, str] = {}
    for path in trees.keys():
        modules_by_path[path] = _module_name_for_path(path, project_root=project_root)
        
    known_modules = _project_modules(list(trees.keys()), project_root=project_root)
    index: dict[str, dict[str, ImportBinding]] = {}



    for path in sorted(trees.keys()):
        module_name = modules_by_path[path]
        bindings: dict[str, ImportBinding] = {}
        tree = trees[path]

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    binding = alias.asname or alias.name.split(".")[0]
                    resolved_module = alias.name if alias.name in known_modules else None
                    bindings[binding] = ImportBinding(
                        binding=binding,
                        kind="import",
                        raw=alias.name,
                        resolved_module=resolved_module,
                        is_project=resolved_module is not None,
                    )
            elif isinstance(node, ast.ImportFrom):
                base = _resolve_relative_base(module_name, node) if node.level else node.module
                for alias in node.names:
                    binding = alias.asname or alias.name
                    resolved_module = None
                    # Checks if the import is a symbol import (e.g. function, class, etc.) or a module import (e.g. file, package, etc.)
                    if base:
                        candidate_symbol_module = f"{base}.{alias.name}"
                        if candidate_symbol_module in known_modules:
                            resolved_module = candidate_symbol_module
                        elif base in known_modules:
                            resolved_module = base
                    bindings[binding] = ImportBinding(
                        binding=binding,
                        kind="from",
                        raw=f"{'.' * node.level}{node.module or ''}:{alias.name}",
                        resolved_module=resolved_module,
                        is_project=resolved_module is not None,
                    )

        index[module_name] = bindings

    return index
