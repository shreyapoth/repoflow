"""Tests for BFS subgraph extraction (depth + cycles)."""

from __future__ import annotations

import unittest

from repoflow.definitions import DefinitionNode
from repoflow.edges_calls import CallEdge
from repoflow.graph import GraphBuilder
from repoflow.subgraph import extract_subgraph_bfs


def _fn(nid: str, q: str) -> DefinitionNode:
    return DefinitionNode(
        node_id=nid,
        kind="function",
        qualname=q,
        file="/t.py",
        lineno=1,
        end_lineno=1,
        source="",
    )


def _edge(fid: str, tid: str, eid: str = "e1") -> CallEdge:
    return CallEdge(
        edge_id=eid,
        kind="call",
        from_node_id=fid,
        to=tid,
        resolution="project",
        lineno=1,
    )


class TestSubgraphBfs(unittest.TestCase):
    def test_depth_zero_only_entry(self) -> None:
        a, b = "node:aaaaaaaaaaaaaaaa", "node:bbbbbbbbbbbbbbbb"
        nodes = {a: _fn(a, "m.a"), b: _fn(b, "m.b")}
        edges = [_edge(a, b, "e1")]
        g = GraphBuilder.build_call_graph(nodes, edges)
        s = extract_subgraph_bfs(g, a, depth_limit=0)
        self.assertEqual(s.node_ids, frozenset({a}))
        self.assertEqual(s.edges, ())

    def test_depth_one_includes_neighbor(self) -> None:
        a, b = "node:aaaaaaaaaaaaaaaa", "node:bbbbbbbbbbbbbbbb"
        nodes = {a: _fn(a, "m.a"), b: _fn(b, "m.b")}
        edges = [_edge(a, b, "e1")]
        g = GraphBuilder.build_call_graph(nodes, edges)
        s = extract_subgraph_bfs(g, a, depth_limit=1)
        self.assertEqual(s.node_ids, frozenset({a, b}))
        self.assertEqual(len(s.edges), 1)

    def test_cycle_terminates_with_unlimited_depth(self) -> None:
        a, b = "node:aaaaaaaaaaaaaaaa", "node:bbbbbbbbbbbbbbbb"
        nodes = {a: _fn(a, "m.a"), b: _fn(b, "m.b")}
        edges = [_edge(a, b, "e1"), _edge(b, a, "e2")]
        g = GraphBuilder.build_call_graph(nodes, edges)
        s = extract_subgraph_bfs(g, a, depth_limit=None)
        self.assertEqual(s.node_ids, frozenset({a, b}))
        self.assertEqual(len(s.edges), 2)

    def test_unknown_entry_empty(self) -> None:
        a = "node:aaaaaaaaaaaaaaaa"
        nodes = {a: _fn(a, "m.a")}
        g = GraphBuilder.build_call_graph(nodes, [])
        s = extract_subgraph_bfs(g, "node:missing", depth_limit=None)
        self.assertEqual(s.node_ids, frozenset())


if __name__ == "__main__":
    unittest.main()
