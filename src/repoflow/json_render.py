"""Render analysis results as the nested JSON contract (v1)."""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from repoflow.definitions import DefinitionNode
from repoflow.edges_calls import CallEdge, ExternalCallDiagnostic
from repoflow.entry import EntryResolution
from repoflow.parse_batch import SyntaxErrorDiagnostic

SCHEMA_VERSION = "1"


def render_analysis_document(
    *,
    project_root: Path,
    entry: EntryResolution,
    depth_limit: int | None,
    nodes: dict[str, DefinitionNode],
    edges: Iterable[CallEdge],
    syntax_errors: Iterable[SyntaxErrorDiagnostic],
    external_calls: Iterable[ExternalCallDiagnostic],
) -> dict[str, Any]:
    """
    Build the v1 nested JSON object (plain ``dict`` / JSON-serializable values).

    ``ambiguous_matches`` uses ``file:lineno`` strings per plan.
    """
    root_str = str(project_root.resolve())

    ambiguous = [f"{m.file}:{m.lineno}" for m in entry.ambiguous_matches]

    nodes_out: dict[str, Any] = {}
    for node_id, n in nodes.items():
        nodes_out[node_id] = {
            "kind": n.kind,
            "qualname": n.qualname,
            "file": n.file,
            "lineno": n.lineno,
            "end_lineno": n.end_lineno,
            "source": n.source,
        }

    edges_out: list[dict[str, Any]] = []
    for e in edges:
        edges_out.append(
            {
                "id": e.edge_id,
                "kind": e.kind,
                "from": e.from_node_id,
                "to": e.to,
                "resolution": e.resolution,
                "lineno": e.lineno,
            }
        )

    syntax_out = [{"path": s.path, "message": s.message} for s in syntax_errors]
    ext_out = [{"context": x.context, "detail": x.detail} for x in external_calls]

    return {
        "schema_version": SCHEMA_VERSION,
        "project_root": root_str,
        "entry": {
            "name": entry.name,
            "node_id": entry.node_id,
            "ambiguous_matches": ambiguous,
        },
        "depth_limit": depth_limit,
        "nodes": nodes_out,
        "edges": edges_out,
        "diagnostics": {
            "syntax_errors": syntax_out,
            "external_calls": ext_out,
        },
    }


def dumps_pretty(document: dict[str, Any]) -> str:
    """JSON text with stable formatting for snapshots / CLI."""
    return json.dumps(document, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
