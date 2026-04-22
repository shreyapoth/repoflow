"""Parse Python source files into ASTs while collecting syntax diagnostics."""

from __future__ import annotations

import ast
from pathlib import Path


class SyntaxErrorDiagnostic:
    """Syntax error captured for a single file."""

    def __init__(self, path: str, message: str) -> None:
        self.path = path
        self.message = message


def parse_python_files(paths: list[Path]) -> tuple[dict[Path, ast.AST], list[SyntaxErrorDiagnostic]]:
    """
    Parse each file independently and continue on syntax errors.

    Returns a tuple of:
    - mapping from file path to parsed AST for successful parses
    - list of syntax diagnostics for files that failed to parse
    """
    trees: dict[Path, ast.AST] = {}
    syntax_errors: list[SyntaxErrorDiagnostic] = []

    for path in paths:
        source = path.read_text(encoding="utf-8")
        try:
            trees[path] = ast.parse(source, filename=str(path))
        except SyntaxError as err:
            line = err.lineno if err.lineno is not None else "?"
            col = err.offset if err.offset is not None else "?"
            msg = err.msg or "invalid syntax"
            syntax_errors.append(
                SyntaxErrorDiagnostic(
                    path=str(path),
                    message=f"{msg} (line {line}, column {col})",
                )
            )

    return trees, syntax_errors
