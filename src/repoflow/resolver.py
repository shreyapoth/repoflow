"""Resolver for classifying call/import targets."""

from __future__ import annotations

import builtins
import sys
from dataclasses import dataclass, field


Resolution = str  # project | stdlib | builtin | external


@dataclass(frozen=True)
class Resolver:
    """Classify symbol/module references without parsing outside project roots."""

    project_roots: set[str]
    stdlib_modules: set[str] = field(default_factory=set)
    builtin_names: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        if not self.stdlib_modules:
            object.__setattr__(self, "stdlib_modules", self._default_stdlib_modules())
        if not self.builtin_names:
            object.__setattr__(self, "builtin_names", set(dir(builtins)))

    def classify(self, name_or_ref: str) -> Resolution:
        """Return one of: project, stdlib, builtin, external."""
        if not name_or_ref:
            return "external"

        top = name_or_ref.split(".")[0]

        if self._is_project(top):
            return "project"
        if top in self.builtin_names:
            return "builtin"
        if top in self.stdlib_modules:
            return "stdlib"
        return "external"

    def _is_project(self, top_name: str) -> bool:
        for root in self.project_roots:
            if top_name == root or top_name.startswith(f"{root}."):
                return True
        return False

    @staticmethod
    def _default_stdlib_modules() -> set[str]:
        names = set(getattr(sys, "stdlib_module_names", set()))
        # A tiny fallback set for environments where stdlib list is incomplete.
        names.update({"ast", "collections", "json", "os", "pathlib", "re", "sys", "typing"})
        return names
