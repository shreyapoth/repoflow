"""Tests for in-memory call graph assembly and reference checks."""

from __future__ import annotations

import unittest

from repoflow.definitions import DefinitionNode
from repoflow.edges_calls import CallEdge
from repoflow.graph import CallGraph, GraphBuilder


def _node(node_id: str, qualname: str = "m.f") -> DefinitionNode:
    return DefinitionNode(
        node_id=node_id,
        kind="function",
        qualname=qualname,
        file="/x.py",
        lineno=1,
        end_lineno=1,
        source="",
    )


class TestGraphBuilder(unittest.TestCase):
    def test_builds_outgoing_adjacency(self) -> None:
        a, b = "node:aaaaaaaaaaaaaaaa", "node:bbbbbbbbbbbbbbbb"
        nodes = {a: _node(a, "m.a"), b: _node(b, "m.b")}
        edges = [
            CallEdge(
                edge_id="edge:1",
                kind="call",
                from_node_id=a,
                to=b,
                resolution="project",
                lineno=2,
            )
        ]
        g = GraphBuilder.build_call_graph(nodes, edges)
        self.assertEqual(g.outgoing[a], tuple(edges))
        self.assertEqual(g.validate_references(), [])

    def test_synthetic_target_ok(self) -> None:
        a = "node:aaaaaaaaaaaaaaaa"
        nodes = {a: _node(a)}
        edges = [
            CallEdge(
                edge_id="edge:2",
                kind="call",
                from_node_id=a,
                to="stdlib:json.loads",
                resolution="stdlib",
                lineno=1,
            )
        ]
        g = GraphBuilder.build_call_graph(nodes, edges)
        self.assertEqual(g.validate_references(), [])

    def test_unknown_from_reports(self) -> None:
        a = "node:aaaaaaaaaaaaaaaa"
        nodes = {a: _node(a)}
        edges = [
            CallEdge(
                edge_id="edge:bad",
                kind="call",
                from_node_id="node:missingfrom",
                to=a,
                resolution="project",
                lineno=1,
            )
        ]
        g = GraphBuilder.build_call_graph(nodes, edges)
        issues = g.validate_references()
        self.assertTrue(any("from_node_id" in msg for msg in issues))

    def test_unknown_project_to_reports(self) -> None:
        a = "node:aaaaaaaaaaaaaaaa"
        nodes = {a: _node(a)}
        edges = [
            CallEdge(
                edge_id="edge:bad2",
                kind="call",
                from_node_id=a,
                to="node:zzzzzzzzzzzzzzzz",
                resolution="project",
                lineno=1,
            )
        ]
        g = GraphBuilder.build_call_graph(nodes, edges)
        issues = g.validate_references()
        self.assertTrue(any("not in nodes" in msg for msg in issues))


if __name__ == "__main__":
    unittest.main()
