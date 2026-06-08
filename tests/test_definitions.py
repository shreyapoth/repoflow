"""Tests for definition indexing (functions, classes, nested defs, lambdas)."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from repoflow.definitions import build_definition_tables


class TestDefinitions(unittest.TestCase):
    def test_extracts_module_definition(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "sample.py"
            source = "x = 1\n"
            path.write_text(source, encoding="utf-8")
            tree = ast.parse(source, filename=str(path))

            index, _ = build_definition_tables({path: tree}, project_root=root, sources={path: source})
            modules = [n for n in index.values() if n.kind == "module"]

            self.assertEqual(len(modules), 1)
            self.assertEqual(modules[0].qualname, "sample")
            self.assertEqual(modules[0].file, str(path))

    def test_extracts_function_definition(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "sample.py"
            source = "def f():\n    return 1\n"
            path.write_text(source, encoding="utf-8")
            tree = ast.parse(source, filename=str(path))

            index, _ = build_definition_tables({path: tree}, project_root=root, sources={path: source})
            functions = [n for n in index.values() if n.kind == "function"]

            self.assertEqual(len(functions), 1)
            self.assertEqual(functions[0].qualname, "sample.f")
            self.assertEqual(functions[0].lineno, 1)

    def test_extracts_class_definition(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "sample.py"
            source = "class C:\n    pass\n"
            path.write_text(source, encoding="utf-8")
            tree = ast.parse(source, filename=str(path))

            index, _ = build_definition_tables({path: tree}, project_root=root, sources={path: source})
            classes = [n for n in index.values() if n.kind == "class"]

            self.assertEqual(len(classes), 1)
            self.assertEqual(classes[0].qualname, "sample.C")

    def test_tracks_scope_for_nested_functions_and_classes(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "sample.py"
            source = (
                "class Outer:\n"
                "    class Inner:\n"
                "        def m(self):\n"
                "            return 1\n"
                "def outer():\n"
                "    def inner():\n"
                "        return 2\n"
                "    return inner()\n"
            )
            path.write_text(source, encoding="utf-8")
            tree = ast.parse(source, filename=str(path))

            index, _ = build_definition_tables({path: tree}, project_root=root, sources={path: source})
            qualnames = {node.qualname for node in index.values()}

            self.assertIn("sample.Outer", qualnames)
            self.assertIn("sample.Outer.Inner", qualnames)
            self.assertIn("sample.Outer.Inner.m", qualnames)
            self.assertIn("sample.outer", qualnames)
            self.assertIn("sample.outer.inner", qualnames)

    def test_generates_deterministic_node_ids(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "sample.py"
            source = "def f():\n    return 1\n"
            path.write_text(source, encoding="utf-8")
            tree = ast.parse(source, filename=str(path))

            first, _ = build_definition_tables({path: tree}, project_root=root, sources={path: source})
            second, _ = build_definition_tables({path: tree}, project_root=root, sources={path: source})

            self.assertEqual(set(first.keys()), set(second.keys()))
            self.assertEqual(
                {k: v.qualname for k, v in first.items()},
                {k: v.qualname for k, v in second.items()},
            )

    def test_builds_nested_function_qualname_correctly(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "sample.py"
            source = (
                "def outer():\n"
                "    def inner():\n"
                "        return 1\n"
                "    return inner\n"
            )
            path.write_text(source, encoding="utf-8")
            tree = ast.parse(source, filename=str(path))

            index, _ = build_definition_tables({path: tree}, project_root=root, sources={path: source})
            qualnames = {n.qualname for n in index.values() if n.kind == "function"}

            self.assertIn("sample.outer", qualnames)
            self.assertIn("sample.outer.inner", qualnames)

    def test_maps_ast_nodes_to_node_ids(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "sample.py"
            source = (
                "class C:\n"
                "    def m(self):\n"
                "        return 1\n"
            )
            path.write_text(source, encoding="utf-8")
            tree = ast.parse(source, filename=str(path))

            index, ast_maps = build_definition_tables(
                {path: tree}, project_root=root, sources={path: source}
            )
            self.assertIn(path, ast_maps)
            self.assertTrue(ast_maps[path])
            self.assertEqual(len(ast_maps[path]), len(index))
            for mapped_node_id in ast_maps[path].values():
                self.assertIn(mapped_node_id, index)

    def test_extracts_source_snippet_when_available(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "sample.py"
            source = "def f():\n    return 1\n"
            path.write_text(source, encoding="utf-8")
            tree = ast.parse(source, filename=str(path))

            index, _ = build_definition_tables({path: tree}, project_root=root, sources={path: source})
            function_nodes = [n for n in index.values() if n.kind == "function"]

            self.assertTrue(function_nodes)
            for node in function_nodes:
                self.assertIn("def f()", node.source)

    def test_builds_definition_table_for_multiple_files(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            a = root / "a.py"
            b = root / "b.py"
            src_a = "def fa():\n    return 1\n"
            src_b = "class B:\n    pass\n"
            a.write_text(src_a, encoding="utf-8")
            b.write_text(src_b, encoding="utf-8")
            trees = {
                a: ast.parse(src_a, filename=str(a)),
                b: ast.parse(src_b, filename=str(b)),
            }

            index, ast_maps = build_definition_tables(
                trees,
                project_root=root,
                sources={a: src_a, b: src_b},
            )
            files = {Path(n.file).name for n in index.values()}

            self.assertEqual(files, {"a.py", "b.py"})
            self.assertIn(a, ast_maps)
            self.assertIn(b, ast_maps)


if __name__ == "__main__":
    unittest.main()
