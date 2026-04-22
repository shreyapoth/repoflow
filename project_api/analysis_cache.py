"""In-memory cache: one :class:`~repoflow.analyze.AnalysisOutputs` per resolved project root."""

from __future__ import annotations

import project_api._paths  # noqa: F401

from pathlib import Path

from repoflow.analyze import AnalysisOutputs, run_full_analysis

_cache: dict[str, AnalysisOutputs] = {}


def get_or_analyze(root: Path) -> AnalysisOutputs:
    """Return cached analysis for ``root``, or run ``run_full_analysis`` once and cache it."""
    key = str(Path(root).resolve())
    if key not in _cache:
        _cache[key] = run_full_analysis(Path(key))
    return _cache[key]


def clear_cache() -> None:
    _cache.clear()


def invalidate_root(root: Path) -> bool:
    """Remove cached analysis for ``root`` if present. Returns whether a key was removed."""
    key = str(Path(root).resolve())
    if key in _cache:
        del _cache[key]
        return True
    return False
