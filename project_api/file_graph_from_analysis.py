"""Build ``file_graph_v1`` JSON from an existing :class:`~repoflow.analyze.AnalysisOutputs`.

Duplicated from ``repoflow.service.build_file_call_graph`` so callers can reuse one
``run_full_analysis`` result without modifying core modules.
"""

from __future__ import annotations

import project_api._paths  # noqa: F401

from pathlib import Path
from typing import Any

from repoflow.analyze import AnalysisOutputs


def file_call_graph_from_analysis(
    analysis: AnalysisOutputs,
    *,
    project_root: Path,
    relative_file: str,
) -> dict[str, Any]:
    root = project_root.resolve()
    file_abs = (root / relative_file).resolve()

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
        return node_id_to_qual.get(to_ref, to_ref)

    def _def_kind_for_target(to_ref: str) -> str | None:
        """AST kind for project targets; None for stdlib/builtin/external synthetic refs."""
        n = analysis.nodes.get(to_ref)
        return n.kind if n else None

    internal_edges: list[dict[str, Any]] = []
    inbound_edges: list[dict[str, Any]] = []
    outbound_edges: list[dict[str, Any]] = []
    adjacency: dict[str, dict[str, list[dict[str, Any]]]] = {
        n.qualname: {"internal": [], "outbound": [], "inbound": []} for n in file_nodes_sorted
    }

    for e in analysis.edges:
        from_in = e.from_node_id in file_node_ids
        to_in = e.to in file_node_ids

        row: dict[str, Any] = {
            "from": _from_label(e.from_node_id),
            "to": _to_label(e.to),
            "resolution": e.resolution,
            "lineno": e.lineno,
        }
        if from_in and not to_in:
            k = _def_kind_for_target(e.to)
            if k:
                row["to_kind"] = k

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
