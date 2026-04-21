"""Tests for definition indexing (functions, classes, nested defs, lambdas)."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from repoflow.definitions import DefinitionNode, build_definition_index


class TestDefinitions(unittest.TestCase):
    def test_indexes_nested_definitions_and_lambdas(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "sample.py"
            source = (
                "def outer(x):\n"
                "    f = lambda y: x + y\n"
                "    def inner(z):\n"
                "        return z\n"
                "    return inner\n"
            )
            path.write_text(source, encoding="utf-8")
            tree = ast.parse(source, filename=str(path))

            index = build_definition_index({path: tree}, project_root=root, sources={path: source})
            nodes = list(index.values())
            kinds = {node.kind for node in nodes}
            qualnames = {node.qualname for node in nodes}

            self.assertIn("module", kinds)
            self.assertIn("function", kinds)
            self.assertIn("lambda", kinds)
            self.assertIn("sample.outer", qualnames)
            self.assertIn("sample.outer.inner", qualnames)
            self.assertTrue(any(q.startswith("sample.outer.<lambda") for q in qualnames))

    def test_node_ids_are_stable_for_same_input(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "stable.py"
            source = "def f():\n    return 1\n"
            tree = ast.parse(source, filename=str(path))

            first = build_definition_index({path: tree}, project_root=root, sources={path: source})
            second = build_definition_index({path: tree}, project_root=root, sources={path: source})

            self.assertEqual(set(first.keys()), set(second.keys()))
            self.assertEqual(
                {k: v.qualname for k, v in first.items()},
                {k: v.qualname for k, v in second.items()},
            )

    def test_source_is_empty_when_no_source_is_provided(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "nosource.py"
            source = "def f():\n    return 1\n"
            tree = ast.parse(source, filename=str(path))

            index = build_definition_index({path: tree}, project_root=root, sources=None)
            function_nodes = [n for n in index.values() if n.kind == "function"]

            self.assertTrue(function_nodes)
            for node in function_nodes:
                self.assertEqual(node.source, "")


if __name__ == "__main__":
    unittest.main()
