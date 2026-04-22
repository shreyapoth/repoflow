"""Full-project analysis: discovery, parse, definitions, and call edges."""

from __future__ import annotations

from pathlib import Path

from repoflow.definitions import DefinitionNode, build_definition_tables
from repoflow.discovery import iter_python_files
from repoflow.edges_calls import CallEdge, ExternalCallDiagnostic, extract_call_edges
from repoflow.imports import infer_project_roots
from repoflow.parse_batch import SyntaxErrorDiagnostic, parse_python_files
from repoflow.resolver import Resolver


class AnalysisOutputs:
    """Everything produced from parsing and edge extraction (full-project graph)."""

    def __init__(
        self,
        nodes: dict[str, DefinitionNode],
        edges: tuple[CallEdge, ...],
        syntax_errors: tuple[SyntaxErrorDiagnostic, ...],
        external_calls: tuple[ExternalCallDiagnostic, ...],
    ) -> None:
        self.nodes = nodes
        self.edges = edges
        self.syntax_errors = syntax_errors
        self.external_calls = external_calls


def run_full_analysis(project_root: Path) -> AnalysisOutputs:
    root = project_root.resolve()
    paths = sorted(iter_python_files(root))
    sources = {p: p.read_text(encoding="utf-8") for p in paths}
    trees, syntax_errors = parse_python_files(paths)
    resolver = Resolver(project_roots=infer_project_roots(paths, project_root=root))
    definitions, ast_maps = build_definition_tables(
        trees, project_root=root, sources=sources
    )
    edges, ext_diag = extract_call_edges(
        trees,
        project_root=root,
        resolver=resolver,
        sources=sources,
        definitions=definitions,
        ast_maps=ast_maps,
    )
    return AnalysisOutputs(
        nodes=definitions,
        edges=tuple(edges),
        syntax_errors=tuple(syntax_errors),
        external_calls=tuple(ext_diag),
    )
