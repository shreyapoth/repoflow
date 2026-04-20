"""Discover Python source files under a project root (no site-packages / stdlib walks)."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

# Directory names (basename) we do not descend into — keeps analysis under the given tree only
# and avoids churn from tooling artifacts.
_SKIP_DIR_NAMES: frozenset[str] = frozenset(
    {
        ".git",
        ".eggs",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".tox",
        ".venv",
        "__pycache__",
        "build",
        "dist",
        "node_modules",
        "venv",
    }
)


def _skip_dir(dirname: str) -> bool:
    if dirname in _SKIP_DIR_NAMES:
        return True
    if dirname.endswith(".egg-info"):
        return True
    return False


def iter_python_files(root: str | os.PathLike[str]) -> Iterator[Path]:
    """
    Yield paths to ``*.py`` files under ``root`` only.

    - Walks the filesystem starting at ``root``; does not follow any path outside
      the resolved root (each yielded path satisfies ``path.is_relative_to(root)``).
    - Skips common non-source directories (``__pycache__``, ``.venv``, ``.git``, etc.).
    - Yields :class:`pathlib.Path` objects with resolved absolute paths, sorted for
      stable ordering.
    """
    root_path = Path(root).resolve()
    if not root_path.is_dir():
        msg = f"Not a directory: {root_path}"
        raise NotADirectoryError(msg)

    for dirpath, dirnames, filenames in os.walk(root_path, topdown=True, followlinks=False):
        # Prune before descending — mutate dirnames in-place for os.walk
        dirnames[:] = [d for d in sorted(dirnames) if not _skip_dir(d)]
        for name in sorted(filenames):
            if not name.endswith(".py"):
                continue
            file_path = Path(dirpath) / name
            resolved = file_path.resolve()
            if not resolved.is_file():
                continue
            # Defensive: ensure we never yield outside ``root_path`` (e.g. odd symlinks)
            try:
                resolved.relative_to(root_path)
            except ValueError:
                continue
            yield resolved
