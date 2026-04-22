"""Shared service helpers for local API/UI workflows."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from repoflow.analyze import run_full_analysis, validate_graph_invariants
from repoflow.definitions import DefinitionNode
from repoflow.discovery import iter_python_files
from repoflow.entry import EntryResolution
from repoflow.graph import GraphBuilder
from repoflow.json_render import render_analysis_document
from repoflow.subgraph import extract_subgraph_bfs


@dataclass(frozen=True)
class FunctionChoice:
    qualname: str
    file: str
    lineno: int
    node_id: str


def list_python_files(root: Path) -> list[str]:
    root = root.resolve()
    return [str(p.relative_to(root)) for p in iter_python_files(root)]


def list_functions_for_file(root: Path, relative_file: str) -> list[FunctionChoice]:
    root = root.resolve()
    file_abs = (root / relative_file).resolve()
    analysis = run_full_analysis(root)
    choices: list[FunctionChoice] = []
    for node in analysis.nodes.values():
        if node.kind not in {"function", "lambda"}:
            continue
        if Path(node.file).resolve() != file_abs:
            continue
        choices.append(
            FunctionChoice(
                qualname=node.qualname,
                file=node.file,
                lineno=node.lineno,
                node_id=node.node_id,
            )
        )
    return sorted(choices, key=lambda n: (n.lineno, n.qualname, n.node_id))


def build_graph_document_for_function(
    root: Path, function_qualname: str, depth_limit: int | None
) -> dict[str, Any]:
    root = root.resolve()
    analysis = run_full_analysis(root)

    target = _pick_by_qualname(analysis.nodes, function_qualname)
    if target is None:
        raise ValueError(f"No function found: {function_qualname}")

    issues = validate_graph_invariants(analysis.nodes, analysis.edges)
    if issues:
        raise RuntimeError(f"Graph invariant violation: {issues[0]}")

    entry = EntryResolution(name=target.qualname, node_id=target.node_id, ambiguous_matches=())
    graph = GraphBuilder.build_call_graph(analysis.nodes, analysis.edges)
    slice_ = extract_subgraph_bfs(graph, target.node_id, depth_limit)
    slice_nodes = {nid: analysis.nodes[nid] for nid in slice_.node_ids}
    return render_analysis_document(
        project_root=root,
        entry=entry,
        depth_limit=depth_limit,
        nodes=slice_nodes,
        edges=slice_.edges,
        syntax_errors=analysis.syntax_errors,
        external_calls=analysis.external_calls,
    )


def build_graph_document_for_file(
    root: Path, relative_file: str, depth_limit: int | None
) -> dict[str, Any]:
    root = root.resolve()
    choices = list_functions_for_file(root, relative_file)
    if not choices:
        raise ValueError(f"No functions found in file: {relative_file}")

    analysis = run_full_analysis(root)
    issues = validate_graph_invariants(analysis.nodes, analysis.edges)
    if issues:
        raise RuntimeError(f"Graph invariant violation: {issues[0]}")

    graph = GraphBuilder.build_call_graph(analysis.nodes, analysis.edges)
    node_ids: set[str] = set()
    edge_ids: set[str] = set()
    merged_edges = []
    for choice in choices:
        slice_ = extract_subgraph_bfs(graph, choice.node_id, depth_limit)
        node_ids.update(slice_.node_ids)
        for edge in slice_.edges:
            if edge.edge_id in edge_ids:
                continue
            edge_ids.add(edge.edge_id)
            merged_edges.append(edge)

    slice_nodes = {nid: analysis.nodes[nid] for nid in sorted(node_ids)}
    # Keep a concrete entry node for compatibility with existing UI selection behavior.
    entry = EntryResolution(
        name=f"{relative_file} (all functions)",
        node_id=choices[0].node_id,
        ambiguous_matches=(),
    )
    return render_analysis_document(
        project_root=root,
        entry=entry,
        depth_limit=depth_limit,
        nodes=slice_nodes,
        edges=merged_edges,
        syntax_errors=analysis.syntax_errors,
        external_calls=analysis.external_calls,
    )


def build_file_call_graph(root: Path, relative_file: str) -> dict[str, Any]:
    """
    File-scoped call graph view (for "what calls what" within a single file).

    Includes:
    - functions: callables defined in the file
    - internal_edges: calls where both ends are in the file
    - inbound_edges: calls from outside into the file
    - outbound_edges: calls from the file to outside (including stdlib/builtin/external)
    - adjacency: per-function nested call lists
    """
    root = root.resolve()
    file_abs = (root / relative_file).resolve()
    analysis = run_full_analysis(root)

    file_nodes = [
        n
        for n in analysis.nodes.values()
        if n.kind in {"function", "lambda"} and Path(n.file).resolve() == file_abs
    ]
    file_nodes_sorted = sorted(file_nodes, key=lambda n: (n.lineno, n.qualname, n.node_id))
    file_node_ids = {n.node_id for n in file_nodes_sorted}

    node_id_to_qual = {nid: n.qualname for nid, n in analysis.nodes.items()}

    def _from_label(from_id: str) -> str:
        return node_id_to_qual.get(from_id, from_id)

    def _to_label(to_ref: str) -> str:
        # project edges reference a node_id; synthetic edges are already "stdlib:json.dumps", etc.
        return node_id_to_qual.get(to_ref, to_ref)

    internal_edges: list[dict[str, Any]] = []
    inbound_edges: list[dict[str, Any]] = []
    outbound_edges: list[dict[str, Any]] = []
    adjacency: dict[str, dict[str, list[dict[str, Any]]]] = {
        n.qualname: {"internal": [], "outbound": [], "inbound": []} for n in file_nodes_sorted
    }

    for e in analysis.edges:
        from_in = e.from_node_id in file_node_ids
        to_in = e.to in file_node_ids

        row = {
            "from": _from_label(e.from_node_id),
            "to": _to_label(e.to),
            "resolution": e.resolution,
            "lineno": e.lineno,
        }

        if from_in and to_in:
            internal_edges.append(row)
            adjacency[row["from"]]["internal"].append(
                {"to": row["to"], "resolution": row["resolution"], "lineno": row["lineno"]}
            )
        elif from_in and not to_in:
            outbound_edges.append(row)
            adjacency[row["from"]]["outbound"].append(
                {"to": row["to"], "resolution": row["resolution"], "lineno": row["lineno"]}
            )
        elif (not from_in) and to_in:
            inbound_edges.append(row)
            adjacency[row["to"]]["inbound"].append(
                {"from": row["from"], "resolution": row["resolution"], "lineno": row["lineno"]}
            )

    return {
        "schema_version": "file_graph_v1",
        "project_root": str(root),
        "file": str(Path(relative_file)),
        "functions": [
            {
                "node_id": n.node_id,
                "qualname": n.qualname,
                "lineno": n.lineno,
                "end_lineno": n.end_lineno,
            }
            for n in file_nodes_sorted
        ],
        "internal_edges": internal_edges,
        "inbound_edges": inbound_edges,
        "outbound_edges": outbound_edges,
        "adjacency": adjacency,
        "diagnostics": {
            "syntax_errors": [{"path": s.path, "message": s.message} for s in analysis.syntax_errors],
            "external_calls": [{"context": x.context, "detail": x.detail} for x in analysis.external_calls],
        },
    }


def _pick_by_qualname(nodes: dict[str, DefinitionNode], qualname: str) -> DefinitionNode | None:
    candidates = [n for n in nodes.values() if n.kind in {"function", "lambda"} and n.qualname == qualname]
    if not candidates:
        return None
    return sorted(candidates, key=lambda n: (n.file, n.lineno, n.node_id))[0]
