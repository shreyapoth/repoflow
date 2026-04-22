"""Extract call edges from analyzed project ASTs."""

from __future__ import annotations

import ast
import hashlib
from pathlib import Path

from repoflow.definitions import DefinitionNode, build_definition_tables
from repoflow.imports import ImportBinding, _module_name_for_path, build_import_index
from repoflow.resolver import Resolver


class ExternalCallDiagnostic:
    """Diagnostic for calls that rely on imports we cannot map into the project graph."""

    def __init__(self, context: str, detail: str) -> None:
        self.context = context
        self.detail = detail


class CallEdge:
    """A directed call edge between two graph nodes (or a synthetic external target)."""

    def __init__(
        self,
        edge_id: str,
        kind: str,
        from_node_id: str,
        to: str,
        resolution: str,
        lineno: int | None,
    ) -> None:
        self.edge_id = edge_id
        self.kind = kind  # "call"
        self.from_node_id = from_node_id
        self.to = to
        self.resolution = resolution
        self.lineno = lineno


def _edge_id(from_node_id: str, to: str, lineno: int | None) -> str:
    raw = f"call|{from_node_id}|{to}|{lineno}"
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()
    return f"edge:{digest[:16]}"


def _synthetic_to(resolution: str, ref: str) -> str:
    return f"{resolution}:{ref}"


class _CallEdgeCollector(ast.NodeVisitor):
    """Walk one module AST and collect call edges / diagnostics (explicit deps, no closure)."""

    def __init__(
        self,
        module_name: str,
        module_id: str,
        ast_map: dict[int, str],
        imports: dict[str, ImportBinding],
        defs_by_qualname: dict[str, list[DefinitionNode]],
        resolver: Resolver,
        edges: list[CallEdge],
        diagnostics: list[ExternalCallDiagnostic],
    ) -> None:
        self._module_name = module_name
        self._ast_map = ast_map
        self._imports = imports
        self._defs_by_qualname = defs_by_qualname
        self._resolver = resolver
        self._edges = edges
        self._diagnostics = diagnostics
        self._scope_ids: list[str] = [module_id]

    @property
    def _current_from_id(self) -> str:
        return self._scope_ids[-1]

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        node_id = self._ast_map.get(id(node))
        if node_id is not None:
            self._scope_ids.append(node_id)
        self.generic_visit(node)
        if node_id is not None:
            self._scope_ids.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        node_id = self._ast_map.get(id(node))
        if node_id is not None:
            self._scope_ids.append(node_id)
        self.generic_visit(node)
        if node_id is not None:
            self._scope_ids.pop()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        node_id = self._ast_map.get(id(node))
        if node_id is not None:
            self._scope_ids.append(node_id)
        self.generic_visit(node)
        if node_id is not None:
            self._scope_ids.pop()

    def visit_Lambda(self, node: ast.Lambda) -> None:
        node_id = self._ast_map.get(id(node))
        if node_id is not None:
            self._scope_ids.append(node_id)
        self.generic_visit(node)
        if node_id is not None:
            self._scope_ids.pop()

    def visit_Call(self, node: ast.Call) -> None:
        self._record_call(node)
        self.generic_visit(node)

    def _record_call(self, node: ast.Call) -> None:
        callee = node.func
        lineno = getattr(node, "lineno", None)

        if isinstance(callee, ast.Name):
            self._record_name_call(callee.id, lineno=lineno)
        elif isinstance(callee, ast.Attribute) and isinstance(callee.value, ast.Name):
            self._record_attribute_call(callee.value.id, callee.attr, lineno=lineno)

    def _record_name_call(self, name: str, lineno: int | None) -> None:
        binding = self._imports.get(name)

        if binding is not None and binding.is_project and binding.resolved_module is not None:
            target_qual = f"{binding.resolved_module}.{name}"
            target = _pick_project_definition(self._defs_by_qualname, target_qual)
            if target is not None:
                self._edges.append(
                    CallEdge(
                        edge_id=_edge_id(
                            from_node_id=self._current_from_id,
                            to=target.node_id,
                            lineno=lineno,
                        ),
                        kind="call",
                        from_node_id=self._current_from_id,
                        to=target.node_id,
                        resolution="project",
                        lineno=lineno,
                    )
                )
                return

            self._diagnostics.append(
                ExternalCallDiagnostic(
                    context=f"{self._module_name}:{lineno}",
                    detail=(
                        f"unresolved project import call `{name}` "
                        f"(module={binding.resolved_module})"
                    ),
                )
            )
            return

        if binding is not None and not binding.is_project and binding.resolved_module is None:
            self._diagnostics.append(
                ExternalCallDiagnostic(
                    context=f"{self._module_name}:{lineno}",
                    detail=f"unresolved import call `{name}` (raw={binding.raw})",
                )
            )

        local_qual = f"{self._module_name}.{name}"
        local_target = _pick_project_definition(self._defs_by_qualname, local_qual)
        if local_target is not None:
            self._edges.append(
                CallEdge(
                    edge_id=_edge_id(
                        from_node_id=self._current_from_id,
                        to=local_target.node_id,
                        lineno=lineno,
                    ),
                    kind="call",
                    from_node_id=self._current_from_id,
                    to=local_target.node_id,
                    resolution="project",
                    lineno=lineno,
                )
            )
            return

        resolution = self._resolver.classify(name)
        to = _synthetic_to(resolution=resolution, ref=name)
        self._edges.append(
            CallEdge(
                edge_id=_edge_id(
                    from_node_id=self._current_from_id,
                    to=to,
                    lineno=lineno,
                ),
                kind="call",
                from_node_id=self._current_from_id,
                to=to,
                resolution=resolution,
                lineno=lineno,
            )
        )

    def _record_attribute_call(self, receiver: str, attr: str, lineno: int | None) -> None:
        binding = self._imports.get(receiver)
        if binding is not None and binding.is_project and binding.resolved_module is not None:
            target_qual = f"{binding.resolved_module}.{attr}"
            target = _pick_project_definition(self._defs_by_qualname, target_qual)
            if target is not None:
                self._edges.append(
                    CallEdge(
                        edge_id=_edge_id(
                            from_node_id=self._current_from_id,
                            to=target.node_id,
                            lineno=lineno,
                        ),
                        kind="call",
                        from_node_id=self._current_from_id,
                        to=target.node_id,
                        resolution="project",
                        lineno=lineno,
                    )
                )
                return

        top = receiver.split(".")[0]
        resolution = self._resolver.classify(top)
        ref = f"{receiver}.{attr}"
        to = _synthetic_to(resolution=resolution, ref=ref)
        self._edges.append(
            CallEdge(
                edge_id=_edge_id(
                    from_node_id=self._current_from_id,
                    to=to,
                    lineno=lineno,
                ),
                kind="call",
                from_node_id=self._current_from_id,
                to=to,
                resolution=resolution,
                lineno=lineno,
            )
        )


def extract_call_edges(
    trees: dict[Path, ast.AST],
    project_root: Path,
    resolver: Resolver,
    sources: dict[Path, str] | None = None,
    definitions: dict[str, DefinitionNode] | None = None,
    ast_maps: dict[Path, dict[int, str]] | None = None,
) -> tuple[list[CallEdge], list[ExternalCallDiagnostic]]:
    """Extract ``ast.Call`` edges with resolver labels.

    If ``definitions`` and ``ast_maps`` are provided (e.g. from a prior
    :func:`repoflow.definitions.build_definition_tables` call), they are reused
    instead of rebuilding tables.
    """
    project_root = project_root.resolve()
    if definitions is None or ast_maps is None:
        definitions, ast_maps = build_definition_tables(
            trees, project_root=project_root, sources=sources
        )
    import_index = build_import_index(trees, project_root=project_root)

    defs_by_qualname: dict[str, list[DefinitionNode]] = {}
    for node in definitions.values():
        defs_by_qualname.setdefault(node.qualname, []).append(node)

    edges: list[CallEdge] = []
    diagnostics: list[ExternalCallDiagnostic] = []

    for path in sorted(trees.keys()):
        tree = trees[path]
        module_name = _module_name_for_path(path, project_root=project_root)
        node_id_lookup = ast_maps[path]
        module_id = node_id_lookup.get(id(tree))
        if module_id is None:
            continue

        imports = import_index.get(module_name, {})

        _CallEdgeCollector(
            module_name=module_name,
            module_id=module_id,
            ast_map=node_id_lookup,
            imports=imports,
            defs_by_qualname=defs_by_qualname,
            resolver=resolver,
            edges=edges,
            diagnostics=diagnostics,
        ).visit(tree)

    return edges, diagnostics


def _pick_project_definition(
    defs_by_qualname: dict[str, list[DefinitionNode]], qualname: str
) -> DefinitionNode | None:
    candidates = defs_by_qualname.get(qualname, [])
    if not candidates:
        return None
    return sorted(candidates, key=lambda n: (n.lineno, n.node_id))[0]
