from __future__ import annotations

from pathlib import Path

from repoflow.service import (
    build_graph_document_for_file,
    list_functions_for_file,
    list_python_files,
)


def test_list_python_files_fixture_root() -> None:
    root = Path(__file__).resolve().parent / "fixtures" / "sample_pkg"
    files = list_python_files(root)
    assert "linear.py" in files
    assert "cycle.py" in files


def test_list_functions_for_file() -> None:
    root = Path(__file__).resolve().parent / "fixtures" / "sample_pkg"
    functions = list_functions_for_file(root, "linear.py")
    qualnames = [f.qualname for f in functions]
    assert "linear.step_a" in qualnames
    assert "linear.step_b" in qualnames


def test_build_graph_document_for_file_includes_all_file_roots() -> None:
    root = Path(__file__).resolve().parent / "fixtures" / "sample_pkg"
    doc = build_graph_document_for_file(root, "linear.py", depth_limit=1)
    assert doc["schema_version"] == "1"
    assert doc["entry"]["node_id"] is not None
    assert doc["nodes"]
    qualnames = {n["qualname"] for n in doc["nodes"].values()}
    assert "linear.step_a" in qualnames
    assert "linear.step_b" in qualnames
