"""Integration tests for :func:`repoflow.analyze.run_full_analysis`."""

from __future__ import annotations

import unittest
from pathlib import Path

from repoflow.analyze import run_full_analysis


FIXTURES_ROOT = Path(__file__).resolve().parent / "fixtures"


class TestRunFullAnalysis(unittest.TestCase):
    def test_fixture_tree_produces_nodes_and_edges(self) -> None:
        out = run_full_analysis(FIXTURES_ROOT)
        self.assertGreater(len(out.nodes), 0)
        self.assertIsInstance(out.edges, tuple)
        self.assertIsInstance(out.syntax_errors, tuple)
        self.assertIsInstance(out.external_calls, tuple)

    def test_syntax_error_in_one_file_does_not_block_others(self) -> None:
        """``sample_pkg/broken.py`` is intentionally invalid; other modules still parse."""
        out = run_full_analysis(FIXTURES_ROOT)
        bad = str(FIXTURES_ROOT / "sample_pkg" / "broken.py")
        self.assertTrue(any(err.path == bad for err in out.syntax_errors))
        # At least one successfully parsed file contributes definitions.
        self.assertTrue(any("sample_pkg" in n.qualname for n in out.nodes.values()))

    def test_temp_minimal_project_has_internal_call_edge(self) -> None:
        """Two-file package: ``a`` calls ``b.g`` via import — at least one project edge."""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pkg = root / "pkg"
            pkg.mkdir()
            (pkg / "__init__.py").write_text("", encoding="utf-8")
            (pkg / "a.py").write_text(
                "from pkg.b import g\n\ndef f():\n    return g()\n",
                encoding="utf-8",
            )
            (pkg / "b.py").write_text("def g():\n    return 1\n", encoding="utf-8")

            out = run_full_analysis(root)
            project_edges = [e for e in out.edges if e.resolution == "project"]
            self.assertGreaterEqual(len(project_edges), 1)


if __name__ == "__main__":
    unittest.main()
