"""Tests for project-local import indexing and relative import resolution."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from repoflow.imports import build_import_index


class TestImports(unittest.TestCase):
    def test_resolves_same_package_and_relative_imports(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pkg = root / "pkg"
            pkg.mkdir()
            (pkg / "__init__.py").write_text("", encoding="utf-8")
            (pkg / "a.py").write_text(
                "from .b import foo as local_foo\n"
                "import pkg.c as cmod\n"
                "from pkg import d\n",
                encoding="utf-8",
            )
            (pkg / "b.py").write_text("def foo():\n    return 1\n", encoding="utf-8")
            (pkg / "c.py").write_text("x = 1\n", encoding="utf-8")
            (pkg / "d.py").write_text("y = 2\n", encoding="utf-8")

            trees = {
                path: ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
                for path in [pkg / "__init__.py", pkg / "a.py", pkg / "b.py", pkg / "c.py", pkg / "d.py"]
            }
            index = build_import_index(trees, project_root=root)
            a_imports = index["pkg.a"]

            self.assertTrue(a_imports["local_foo"].is_project)
            self.assertEqual(a_imports["local_foo"].resolved_module, "pkg.b")

            self.assertTrue(a_imports["cmod"].is_project)
            self.assertEqual(a_imports["cmod"].resolved_module, "pkg.c")

            self.assertTrue(a_imports["d"].is_project)
            self.assertEqual(a_imports["d"].resolved_module, "pkg.d")

    def test_external_imports_are_not_marked_project(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "m.py"
            path.write_text("import requests\n", encoding="utf-8")
            trees = {path: ast.parse(path.read_text(encoding="utf-8"), filename=str(path))}

            index = build_import_index(trees, project_root=root)
            binding = index["m"]["requests"]

            self.assertFalse(binding.is_project)
            self.assertIsNone(binding.resolved_module)

    def test_src_layout_normalizes_module_names(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pkg = root / "src" / "pkg"
            pkg.mkdir(parents=True)
            (pkg / "__init__.py").write_text("", encoding="utf-8")
            (pkg / "a.py").write_text(
                "from pkg.b import foo\n"
                "def run():\n"
                "    return foo()\n",
                encoding="utf-8",
            )
            (pkg / "b.py").write_text("def foo():\n    return 1\n", encoding="utf-8")

            trees = {
                path: ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
                for path in [pkg / "__init__.py", pkg / "a.py", pkg / "b.py"]
            }
            index = build_import_index(trees, project_root=root)
            a_imports = index["pkg.a"]

            self.assertTrue(a_imports["foo"].is_project)
            self.assertEqual(a_imports["foo"].resolved_module, "pkg.b")


if __name__ == "__main__":
    unittest.main()
