"""Tests for definition indexing (functions, classes, nested defs, lambdas)."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from repoflow.definitions import DefinitionNode, build_definition_tables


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

            index, _ = build_definition_tables({path: tree}, project_root=root, sources={path: source})
            nodes = list(index.values())
            kinds = {node.kind for node in nodes}
            qualnames = {node.qualname for node in nodes}

            self.assertIn("module", kinds)
            self.assertIn("function", kinds)
            self.assertIn("lambda", kinds)
            self.assertIn("sample.outer", qualnames)
            self.assertIn("sample.outer.inner", qualnames)
            self.assertTrue(any(q.startswith("sample.outer.<lambda") for q in qualnames))

    def test_module_qualname_is_not_duplicated(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            src = root / "src" / "pkg"
            src.mkdir(parents=True)
            path = src / "mod.py"
            path.write_text("def f():\n    return 1\n", encoding="utf-8")
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            index, _ = build_definition_tables({path: tree}, project_root=root, sources={path: path.read_text(encoding="utf-8")})
            modules = [n for n in index.values() if n.kind == "module"]
            self.assertEqual(len(modules), 1)
            self.assertEqual(modules[0].qualname, "pkg.mod")
            self.assertEqual(
                [n.qualname for n in index.values() if n.kind == "function"],
                ["pkg.mod.f"],
            )

    def test_node_ids_are_stable_for_same_input(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "stable.py"
            source = "def f():\n    return 1\n"
            tree = ast.parse(source, filename=str(path))

            first, _ = build_definition_tables({path: tree}, project_root=root, sources={path: source})
            second, _ = build_definition_tables({path: tree}, project_root=root, sources={path: source})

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

            index, _ = build_definition_tables({path: tree}, project_root=root, sources=None)
            function_nodes = [n for n in index.values() if n.kind == "function"]

            self.assertTrue(function_nodes)
            for node in function_nodes:
                self.assertEqual(node.source, "")


if __name__ == "__main__":
    unittest.main()
