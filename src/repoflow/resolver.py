"""Resolver for classifying call/import targets."""

from __future__ import annotations

import builtins
import sys


Resolution = str  


class Resolver:
    """Classify symbol/module references without parsing outside project roots."""

    def __init__(
        self,
        project_roots: set[str],
        stdlib_modules: set[str] | None = None,
        builtin_names: set[str] | None = None,
    ) -> None:
        self.project_roots = project_roots
        self.stdlib_modules = stdlib_modules or self._default_stdlib_modules()
        self.builtin_names = builtin_names or set(dir(builtins))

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
        names.update({"ast", "collections", "json", "os", "pathlib", "re", "sys", "typing"})
        return names
