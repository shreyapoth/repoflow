"""Subprocess integration tests for ``python -m repoflow`` / ``repoflow`` CLI."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = str(REPO_ROOT / "src")
FIXTURES = REPO_ROOT / "tests" / "fixtures"


def _run_repoflow(*args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONPATH": SRC}
    return subprocess.run(
        [sys.executable, "-m", "repoflow", *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


class TestCliIntegration(unittest.TestCase):
    def test_success_depth_zero(self) -> None:
        r = _run_repoflow(
            "--root",
            str(FIXTURES),
            "--function",
            "sample_pkg.linear.step_a",
            "--depth",
            "0",
        )
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["schema_version"], "1")
        self.assertIsNotNone(data["entry"]["node_id"])
        qualnames = {n["qualname"] for n in data["nodes"].values()}
        self.assertEqual(qualnames, {"sample_pkg.linear.step_a"})

    def test_depth_one_includes_callee(self) -> None:
        r = _run_repoflow(
            "--root",
            str(FIXTURES),
            "--function",
            "sample_pkg.linear.step_a",
            "--depth",
            "1",
        )
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        data = json.loads(r.stdout)
        qualnames = {n["qualname"] for n in data["nodes"].values()}
        self.assertEqual(
            qualnames,
            {"sample_pkg.linear.step_a", "sample_pkg.linear.step_b"},
        )

    def test_unlimited_depth_cycle(self) -> None:
        r = _run_repoflow(
            "--root",
            str(FIXTURES),
            "--function",
            "sample_pkg.cycle.spin_a",
        )
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        data = json.loads(r.stdout)
        self.assertIsNone(data["depth_limit"])
        qualnames = {n["qualname"] for n in data["nodes"].values()}
        self.assertEqual(
            qualnames,
            {"sample_pkg.cycle.spin_a", "sample_pkg.cycle.spin_b"},
        )
        self.assertEqual(len(data["edges"]), 2)

    def test_entry_not_found_exit_code(self) -> None:
        r = _run_repoflow(
            "--root",
            str(FIXTURES),
            "--function",
            "sample_pkg.linear.not_a_real_function",
        )
        self.assertEqual(r.returncode, 3)
        data = json.loads(r.stdout)
        self.assertIsNone(data["entry"]["node_id"])
        self.assertEqual(data["entry"]["ambiguous_matches"], [])

    def test_syntax_error_recorded_in_diagnostics(self) -> None:
        r = _run_repoflow(
            "--root",
            str(FIXTURES),
            "--function",
            "sample_pkg.linear.step_a",
        )
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        data = json.loads(r.stdout)
        paths = [e["path"] for e in data["diagnostics"]["syntax_errors"]]
        self.assertTrue(any(p.endswith("broken.py") for p in paths))

    def test_out_writes_file(self) -> None:
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.json"
            r = _run_repoflow(
                "--root",
                str(FIXTURES),
                "--function",
                "sample_pkg.linear.step_c",
                "--out",
                str(out),
            )
            self.assertEqual(r.returncode, 0, msg=r.stderr)
            self.assertEqual(r.stdout, "")
            text = out.read_text(encoding="utf-8")
            data = json.loads(text)
            self.assertEqual(data["schema_version"], "1")

    def test_file_graph_emits_internal_edges(self) -> None:
        r = _run_repoflow(
            "--root",
            str(REPO_ROOT),
            "--file-graph",
            "src/repoflow/cli.py",
        )
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["schema_version"], "file_graph_v1")
        quals = {f["qualname"] for f in data["functions"]}
        self.assertTrue({"repoflow.cli.main", "repoflow.cli._build_document", "repoflow.cli._write_output"}.issubset(quals))
        internal = {(e["from"], e["to"]) for e in data["internal_edges"]}
        self.assertIn(("repoflow.cli.main", "repoflow.cli._build_document"), internal)
        self.assertIn(("repoflow.cli.main", "repoflow.cli._write_output"), internal)
        self.assertIn("adjacency", data)
        self.assertIn("repoflow.cli.main", data["adjacency"])
        self.assertIn("internal", data["adjacency"]["repoflow.cli.main"])
        main_internal_targets = {
            edge["to"] for edge in data["adjacency"]["repoflow.cli.main"]["internal"]
        }
        self.assertIn("repoflow.cli._build_document", main_internal_targets)
        self.assertIn("repoflow.cli._write_output", main_internal_targets)


if __name__ == "__main__":
    unittest.main()
