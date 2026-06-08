"""Tests for batch parsing with per-file syntax diagnostics."""

from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from repoflow.parse_batch import parse_python_files


class TestParseBatch(unittest.TestCase):
    def test_parses_valid_python_file(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "valid.py"
            path.write_text("def f():\n    return 42\n", encoding="utf-8")

            trees, syntax_errors = parse_python_files([path])

            self.assertEqual(set(trees.keys()), {path})
            self.assertEqual(syntax_errors, [])

    def test_returns_diagnostic_for_invalid_syntax(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad = root / "bad.py"
            bad.write_text("def broken(:\n    pass\n", encoding="utf-8")

            trees, syntax_errors = parse_python_files([bad])

            self.assertEqual(trees, {})
            self.assertEqual(len(syntax_errors), 1)
            self.assertEqual(syntax_errors[0].path, str(bad))
            self.assertIn("line", syntax_errors[0].message)

    def test_mixed_valid_and_invalid_files(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            good = root / "good.py"
            bad = root / "bad.py"

            good.write_text("x = 1\n", encoding="utf-8")
            bad.write_text("def broken(:\n    pass\n", encoding="utf-8")

            trees, syntax_errors = parse_python_files([good, bad])

            self.assertIn(good, trees)
            self.assertNotIn(bad, trees)
            self.assertEqual(len(syntax_errors), 1)
            self.assertEqual(syntax_errors[0].path, str(bad))
            self.assertIn("line", syntax_errors[0].message)

    def test_empty_path_list(self) -> None:
        trees, syntax_errors = parse_python_files([])
        self.assertEqual(trees, {})
        self.assertEqual(syntax_errors, [])


if __name__ == "__main__":
    unittest.main()
