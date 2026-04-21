"""Tests for extracting call edges."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from repoflow.edges_calls import extract_call_edges
from repoflow.resolver import Resolver


class TestCallEdges(unittest.TestCase):
    def test_resolves_project_calls_via_imports(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pkg = root / "pkg"
            pkg.mkdir()
            (pkg / "__init__.py").write_text("", encoding="utf-8")
            (pkg / "a.py").write_text(
                "from .b import g\n\n"
                "def f():\n"
                "    return g()\n",
                encoding="utf-8",
            )
            (pkg / "b.py").write_text(
                "def g():\n"
                "    return 1\n",
                encoding="utf-8",
            )

            sources = {
                path: path.read_text(encoding="utf-8")
                for path in [pkg / "__init__.py", pkg / "a.py", pkg / "b.py"]
            }
            trees = {path: ast.parse(text, filename=str(path)) for path, text in sources.items()}

            resolver = Resolver(project_roots={"pkg"})
            edges, diagnostics = extract_call_edges(
                trees, project_root=root, resolver=resolver, sources=sources
            )

            self.assertEqual(diagnostics, [])
            project_edges = [e for e in edges if e.resolution == "project"]
            self.assertEqual(len(project_edges), 1)
            self.assertEqual(project_edges[0].kind, "call")
            self.assertTrue(project_edges[0].to.startswith("node:"))

    def test_records_external_calls_for_unresolved_import(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pkg = root / "pkg"
            pkg.mkdir()
            (pkg / "__init__.py").write_text("", encoding="utf-8")
            (pkg / "a.py").write_text(
                "from . import missing\n\n"
                "def f():\n"
                "    return missing()\n",
                encoding="utf-8",
            )

            sources = {path: path.read_text(encoding="utf-8") for path in [pkg / "__init__.py", pkg / "a.py"]}
            trees = {path: ast.parse(text, filename=str(path)) for path, text in sources.items()}

            resolver = Resolver(project_roots={"pkg"})
            edges, diagnostics = extract_call_edges(
                trees, project_root=root, resolver=resolver, sources=sources
            )

            self.assertTrue(diagnostics)
            self.assertTrue(
                any("unresolved project import call `missing`" in d.detail for d in diagnostics)
            )
            self.assertEqual(edges, [])


if __name__ == "__main__":
    unittest.main()
