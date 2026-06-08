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

    def test_resolves_local_function_calls(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pkg = root / "pkg"
            pkg.mkdir()
            (pkg / "__init__.py").write_text("", encoding="utf-8")
            (pkg / "a.py").write_text(
                "def g():\n"
                "    return 1\n"
                "def f():\n"
                "    return g()\n",
                encoding="utf-8",
            )

            sources = {
                path: path.read_text(encoding="utf-8")
                for path in [pkg / "__init__.py", pkg / "a.py"]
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

    def test_emits_diagnostic_for_unresolved_project_import(self) -> None:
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

    def test_classifies_builtin_calls_correctly(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            p = root / "solo.py"
            p.write_text("def f():\n    return len([])\n", encoding="utf-8")
            sources = {p: p.read_text(encoding="utf-8")}
            trees = {p: ast.parse(sources[p], filename=str(p))}

            resolver = Resolver(project_roots=set())
            edges, diagnostics = extract_call_edges(
                trees, project_root=root, resolver=resolver, sources=sources
            )

            self.assertEqual(diagnostics, [])
            builtin_edges = [e for e in edges if e.resolution == "builtin"]
            self.assertTrue(any(e.to == "builtin:len" for e in builtin_edges))

    def test_tracks_scope_for_nested_functions(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pkg = root / "pkg"
            pkg.mkdir()
            (pkg / "__init__.py").write_text("", encoding="utf-8")
            (pkg / "a.py").write_text(
                "def outer():\n"
                "    def inner():\n"
                "        return 1\n"
                "    return inner()\n"
                "def caller():\n"
                "    return outer()\n"
                "def top():\n"
                "    return caller()\n",
                encoding="utf-8",
            )

            sources = {
                path: path.read_text(encoding="utf-8")
                for path in [pkg / "__init__.py", pkg / "a.py"]
            }
            trees = {path: ast.parse(text, filename=str(path)) for path, text in sources.items()}

            resolver = Resolver(project_roots={"pkg"})
            edges, diagnostics = extract_call_edges(
                trees, project_root=root, resolver=resolver, sources=sources
            )

            self.assertEqual(diagnostics, [])
            project_edges = [e for e in edges if e.resolution == "project"]
            self.assertEqual(len(project_edges), 2)
            from_ids = {e.from_node_id for e in project_edges}
            self.assertEqual(len(from_ids), 2)

    def test_resolves_attribute_calls_on_project_imports(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pkg = root / "pkg"
            pkg.mkdir()
            (pkg / "__init__.py").write_text("", encoding="utf-8")
            (pkg / "helpers.py").write_text(
                "def run():\n"
                "    return 7\n",
                encoding="utf-8",
            )
            (pkg / "a.py").write_text(
                "import pkg.helpers as helpers\n\n"
                "def f():\n"
                "    return helpers.run()\n",
                encoding="utf-8",
            )

            sources = {
                path: path.read_text(encoding="utf-8")
                for path in [pkg / "__init__.py", pkg / "a.py", pkg / "helpers.py"]
            }
            trees = {path: ast.parse(text, filename=str(path)) for path, text in sources.items()}

            resolver = Resolver(project_roots={"pkg"})
            edges, diagnostics = extract_call_edges(
                trees, project_root=root, resolver=resolver, sources=sources
            )

            self.assertEqual(diagnostics, [])
            project_edges = [e for e in edges if e.resolution == "project"]
            self.assertEqual(len(project_edges), 1)
            self.assertTrue(project_edges[0].to.startswith("node:"))

    def test_falls_back_to_synthetic_for_unresolved_calls(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            p = root / "solo.py"
            p.write_text(
                "def f():\n"
                "    return mystery_fn()\n",
                encoding="utf-8",
            )
            sources = {p: p.read_text(encoding="utf-8")}
            trees = {p: ast.parse(sources[p], filename=str(p))}

            resolver = Resolver(project_roots=set())
            edges, diagnostics = extract_call_edges(
                trees, project_root=root, resolver=resolver, sources=sources
            )

            self.assertEqual(diagnostics, [])
            self.assertEqual(len(edges), 1)
            self.assertEqual(edges[0].resolution, "external")
            self.assertEqual(edges[0].to, "external:mystery_fn")

    def test_extracts_edges_from_multiple_files(self) -> None:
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
                "    return 1\n\n"
                "def f():\n"
                "    return g()\n",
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
            project_edges = [e for e in edges if e.resolution == "project" and e.kind == "call"]
            self.assertEqual(len(project_edges), 2)


if __name__ == "__main__":
    unittest.main()
