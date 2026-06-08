"""Tests for repoflow.discovery.iter_python_files."""

from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from repoflow.discovery import iter_python_files


class TestIterPythonFiles(unittest.TestCase):
    def test_yields_only_py_under_root(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            root_resolved = root.resolve()
            (root / "a.py").write_text("x = 1\n", encoding="utf-8")
            sub = root / "pkg"
            sub.mkdir()
            (sub / "b.py").write_text("y = 2\n", encoding="utf-8")
            (root / "readme.txt").write_text("no\n", encoding="utf-8")

            found = sorted(iter_python_files(root))
            self.assertEqual(found, [root_resolved / "a.py", root_resolved / "pkg" / "b.py"])
            for p in found:
                self.assertTrue(p.is_absolute())
                self.assertTrue(p.is_relative_to(root_resolved))

    def test_skips_pycache_and_pruned_dirs(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            root_resolved = root.resolve()
            (root / "keep.py").write_text("", encoding="utf-8")
            bad = root / "__pycache__"
            bad.mkdir()
            (bad / "not_seen.py").write_text("", encoding="utf-8")
            venv = root / ".venv"
            venv.mkdir()
            (venv / "site.py").write_text("", encoding="utf-8")

            found = list(iter_python_files(root))
            self.assertEqual(found, [root_resolved / "keep.py"])

    def test_skips_egg_info_dirs(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            root_resolved = root.resolve()
            (root / "app.py").write_text("", encoding="utf-8")
            egg = root / "mypkg-0.1.egg-info"
            egg.mkdir()
            (egg / "PKG-INFO").write_text("", encoding="utf-8")
            (egg / "stowaway.py").write_text("x = 1\n", encoding="utf-8")

            found = list(iter_python_files(root))
            self.assertEqual(found, [root_resolved / "app.py"])

    def test_non_directory_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            f = Path(tmp) / "file.py"
            f.write_text("", encoding="utf-8")
            with self.assertRaises(NotADirectoryError):
                list(iter_python_files(f))


if __name__ == "__main__":
    unittest.main()
