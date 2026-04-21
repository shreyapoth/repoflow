"""Tests for entry name → node_id resolution."""

from __future__ import annotations

import unittest

from repoflow.definitions import DefinitionNode
from repoflow.entry import resolve_entry


def _fn(
    node_id: str,
    qualname: str,
    *,
    file: str = "/a.py",
    lineno: int = 1,
    kind: str = "function",
) -> DefinitionNode:
    return DefinitionNode(
        node_id=node_id,
        kind=kind,
        qualname=qualname,
        file=file,
        lineno=lineno,
        end_lineno=lineno,
        source="",
    )


class TestResolveEntry(unittest.TestCase):
    def test_unique_match(self) -> None:
        n = _fn("node:1111111111111111", "pkg.f")
        nodes = {n.node_id: n}
        r = resolve_entry("pkg.f", nodes)
        self.assertTrue(r.is_unique)
        self.assertEqual(r.node_id, "node:1111111111111111")
        self.assertEqual(r.ambiguous_matches, ())

    def test_not_found(self) -> None:
        n = _fn("node:1111111111111111", "pkg.f")
        r = resolve_entry("pkg.other", {n.node_id: n})
        self.assertTrue(r.is_not_found)
        self.assertIsNone(r.node_id)

    def test_ambiguous_same_qualname(self) -> None:
        """Two indexed nodes with identical qualname (rare but possible to represent)."""
        a = _fn("node:aaaaaaaaaaaaaaaa", "dup.f", file="/x.py", lineno=1)
        b = _fn("node:bbbbbbbbbbbbbbbb", "dup.f", file="/y.py", lineno=2)
        nodes = {a.node_id: a, b.node_id: b}
        r = resolve_entry("dup.f", nodes)
        self.assertTrue(r.is_ambiguous)
        self.assertIsNone(r.node_id)
        self.assertEqual(len(r.ambiguous_matches), 2)
        files_lines = {(m.file, m.lineno) for m in r.ambiguous_matches}
        self.assertEqual(files_lines, {("/x.py", 1), ("/y.py", 2)})

    def test_ignores_module_and_class(self) -> None:
        mod = DefinitionNode(
            node_id="node:mod",
            kind="module",
            qualname="pkg",
            file="/pkg/__init__.py",
            lineno=1,
            end_lineno=None,
            source="",
        )
        nodes = {mod.node_id: mod}
        r = resolve_entry("pkg", nodes)
        self.assertTrue(r.is_not_found)


if __name__ == "__main__":
    unittest.main()
