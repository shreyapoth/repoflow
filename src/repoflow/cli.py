"""Command-line interface: analyze a tree, slice from an entry function, emit JSON."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from repoflow.analyze import AnalysisOutputs, run_full_analysis, validate_graph_invariants
from repoflow.entry import resolve_entry
from repoflow.graph import GraphBuilder
from repoflow.json_render import dumps_pretty, render_analysis_document
from repoflow.service import build_file_call_graph
from repoflow.subgraph import extract_subgraph_bfs


EXIT_OK = 0
EXIT_RUN_ERROR = 1
EXIT_AMBIGUOUS_ENTRY = 2
EXIT_ENTRY_NOT_FOUND = 3


def _build_document(
    analysis: AnalysisOutputs,
    *,
    project_root: Path,
    function_name: str,
    depth_limit: int | None,
) -> tuple[dict[str, Any], int]:
    """
    Resolve entry, slice graph, render v1 JSON.

    Returns ``(document, exit_code)`` where ``exit_code`` is 0 on success,
    ``EXIT_AMBIGUOUS_ENTRY`` or ``EXIT_ENTRY_NOT_FOUND`` when the name does not
    identify exactly one function or lambda.
    """
    entry = resolve_entry(function_name, analysis.nodes)
    if entry.is_ambiguous:
        doc = render_analysis_document(
            project_root=project_root,
            entry=entry,
            depth_limit=depth_limit,
            nodes={},
            edges=[],
            syntax_errors=analysis.syntax_errors,
            external_calls=analysis.external_calls,
        )
        return doc, EXIT_AMBIGUOUS_ENTRY
    if entry.is_not_found:
        doc = render_analysis_document(
            project_root=project_root,
            entry=entry,
            depth_limit=depth_limit,
            nodes={},
            edges=[],
            syntax_errors=analysis.syntax_errors,
            external_calls=analysis.external_calls,
        )
        return doc, EXIT_ENTRY_NOT_FOUND

    issues = validate_graph_invariants(analysis.nodes, analysis.edges)
    if issues:
        return (
            {
                "error": "graph_invariant_violation",
                "messages": issues,
            },
            EXIT_RUN_ERROR,
        )

    graph = GraphBuilder.build_call_graph(analysis.nodes, analysis.edges)
    assert entry.node_id is not None
    slice_ = extract_subgraph_bfs(graph, entry.node_id, depth_limit)
    slice_nodes = {nid: analysis.nodes[nid] for nid in slice_.node_ids}
    doc = render_analysis_document(
        project_root=project_root,
        entry=entry,
        depth_limit=depth_limit,
        nodes=slice_nodes,
        edges=slice_.edges,
        syntax_errors=analysis.syntax_errors,
        external_calls=analysis.external_calls,
    )
    return doc, EXIT_OK


def _write_output(text: str, out_path: Path | None) -> None:
    if out_path is None:
        sys.stdout.write(text)
        return
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments, run analysis, print JSON, return a process exit code."""
    parser = argparse.ArgumentParser(
        prog="repoflow",
        description=(
            "Analyze Python files under a directory and emit a call subgraph as nested JSON."
        ),
    )
    parser.add_argument(
        "--root",
        required=True,
        type=Path,
        help="Project directory to analyze (only files under this path are read).",
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--function",
        dest="function",
        default=None,
        metavar="QUALNAME",
        help=(
            "Exact definition qualname to start from (functions and lambdas only), "
            "e.g. ``sample_pkg.linear.step_a``. If multiple definitions share this qualname, "
            "the tool exits with code "
            f"{EXIT_AMBIGUOUS_ENTRY} and lists ``file:lineno`` in ``entry.ambiguous_matches``."
        ),
    )
    mode.add_argument(
        "--file-graph",
        dest="file_graph",
        default=None,
        metavar="FILE",
        help=(
            "Emit a file-scoped call adjacency document (functions + internal/inbound/outbound edges). "
            "Path should be relative to --root."
        ),
    )
    parser.add_argument(
        "--depth",
        type=int,
        default=None,
        metavar="N",
        help=(
            "Maximum BFS hop distance from the entry (0 = entry only). "
            "Omit for unlimited expansion (``depth_limit: null`` in JSON)."
        ),
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        metavar="FILE",
        help="Write JSON to this path instead of stdout.",
    )
    ns = parser.parse_args(argv)

    if ns.depth is not None and ns.depth < 0:
        parser.error("--depth must be >= 0")

    root: Path = ns.root
    try:
        if ns.file_graph is not None:
            doc = build_file_call_graph(root, ns.file_graph)
            code = EXIT_OK
        else:
            analysis = run_full_analysis(root)
            doc, code = _build_document(
                analysis,
                project_root=root,
                function_name=ns.function,
                depth_limit=ns.depth,
            )
    except (OSError, NotADirectoryError) as err:
        print(f"repoflow: {err}", file=sys.stderr)
        return EXIT_RUN_ERROR

    if "schema_version" in doc:
        text = dumps_pretty(doc)
    else:
        text = json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True) + "\n"

    _write_output(text, ns.out)

    if code == EXIT_AMBIGUOUS_ENTRY:
        locs = doc.get("entry", {}).get("ambiguous_matches", [])
        print(
            "repoflow: ambiguous entry — multiple definitions match this qualname:\n  "
            + "\n  ".join(locs),
            file=sys.stderr,
        )
    elif code == EXIT_ENTRY_NOT_FOUND:
        print(
            "repoflow: no function or lambda found with this exact qualname.",
            file=sys.stderr,
        )

    if doc.get("error") == "graph_invariant_violation":
        print("repoflow: internal graph validation failed:", file=sys.stderr)
        for msg in doc.get("messages", []):
            print(f"  {msg}", file=sys.stderr)

    return code


if __name__ == "__main__":
    raise SystemExit(main())
