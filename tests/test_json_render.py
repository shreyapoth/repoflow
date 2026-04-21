"""Tests for v1 JSON document rendering."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from repoflow.definitions import DefinitionNode
from repoflow.edges_calls import CallEdge, ExternalCallDiagnostic
from repoflow.entry import EntryResolution
from repoflow.json_render import SCHEMA_VERSION, dumps_pretty, render_analysis_document
from repoflow.parse_batch import SyntaxErrorDiagnostic


class TestJsonRender(unittest.TestCase):
    def test_round_trip_parse(self) -> None:
        n = DefinitionNode(
            node_id="node:abc123456789abcd",
            kind="function",
            qualname="pkg.f",
            file="/x.py",
            lineno=2,
            end_lineno=3,
            source="def f(): pass",
        )
        entry = EntryResolution(name="pkg.f", node_id=n.node_id, ambiguous_matches=())
        edge = CallEdge(
            edge_id="edge:1",
            kind="call",
            from_node_id=n.node_id,
            to="builtin:len",
            resolution="builtin",
            lineno=3,
        )
        doc = render_analysis_document(
            project_root=Path("/proj"),
            entry=entry,
            depth_limit=None,
            nodes={n.node_id: n},
            edges=[edge],
            syntax_errors=[
                SyntaxErrorDiagnostic(path="/bad.py", message="oops (line 1, column 1)")
            ],
            external_calls=[ExternalCallDiagnostic(context="m:1", detail="x")],
        )
        text = dumps_pretty(doc)
        back = json.loads(text)
        self.assertEqual(back["schema_version"], SCHEMA_VERSION)
        self.assertEqual(back["entry"]["node_id"], n.node_id)
        self.assertEqual(back["nodes"][n.node_id]["qualname"], "pkg.f")
        self.assertEqual(len(back["edges"]), 1)
        self.assertEqual(back["edges"][0]["kind"], "call")
        self.assertIsNone(back["depth_limit"])
        self.assertEqual(len(back["diagnostics"]["syntax_errors"]), 1)

    def test_ambiguous_entry_serializes_file_lineno(self) -> None:
        from repoflow.entry import AmbiguousEntryMatch

        amb = (
            AmbiguousEntryMatch(
                node_id="n1",
                qualname="d.f",
                file="/a.py",
                lineno=10,
            ),
        )
        entry = EntryResolution(name="d.f", node_id=None, ambiguous_matches=amb)
        doc = render_analysis_document(
            project_root=Path("/p"),
            entry=entry,
            depth_limit=2,
            nodes={},
            edges=[],
            syntax_errors=[],
            external_calls=[],
        )
        self.assertEqual(doc["entry"]["ambiguous_matches"], ["/a.py:10"])


if __name__ == "__main__":
    unittest.main()
