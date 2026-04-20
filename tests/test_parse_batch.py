"""Tests for batch parsing with per-file syntax diagnostics."""

from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from repoflow.parse_batch import parse_python_files


class TestParseBatch(unittest.TestCase):
    def test_bad_file_does_not_stop_other_parses(self) -> None:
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

    def test_all_valid_files_parse_without_diagnostics(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = root / "a.py"
            b = root / "b.py"
            a.write_text("v = 10\n", encoding="utf-8")
            b.write_text("def f():\n    return 42\n", encoding="utf-8")

            trees, syntax_errors = parse_python_files([a, b])

            self.assertEqual(set(trees.keys()), {a, b})
            self.assertEqual(syntax_errors, [])


if __name__ == "__main__":
    unittest.main()
