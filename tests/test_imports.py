"""Tests for project-local import indexing and relative import resolution."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from repoflow.imports import build_import_index, get_project_module_names, infer_project_roots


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

    def test_get_project_module_names_and_infer_roots(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pkg = root / "pkg"
            pkg.mkdir()
            p_init = pkg / "__init__.py"
            p_mod = pkg / "mod.py"
            p_init.write_text("", encoding="utf-8")
            p_mod.write_text("x = 1\n", encoding="utf-8")

            paths = [p_init, p_mod]
            self.assertEqual(get_project_module_names(paths, root), {"pkg", "pkg.mod"})
            self.assertEqual(infer_project_roots(paths, project_root=root), {"pkg"})

    def test_last_import_wins_on_duplicate_local_name(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            p = root / "dup.py"
            p.write_text(
                "import os\n"
                "import pathlib as os\n",  # second `import` rebinds the name `os`
                encoding="utf-8",
            )
            tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
            index = build_import_index({p: tree}, project_root=root)
            b = index["dup"]["os"]
            self.assertEqual(b.raw, "pathlib")
            self.assertFalse(b.is_project)


if __name__ == "__main__":
    unittest.main()
