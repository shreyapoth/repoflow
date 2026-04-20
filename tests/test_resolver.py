"""Tests for classifying references as project/stdlib/builtin/external."""

from __future__ import annotations

import unittest

from repoflow.resolver import Resolver


class TestResolver(unittest.TestCase):
    def test_classifies_project(self) -> None:
        resolver = Resolver(project_roots={"pkg", "pkg.sub"})
        self.assertEqual(resolver.classify("pkg"), "project")
        self.assertEqual(resolver.classify("pkg.sub.mod"), "project")

    def test_classifies_stdlib(self) -> None:
        resolver = Resolver(project_roots={"pkg"})
        self.assertEqual(resolver.classify("json"), "stdlib")
        self.assertEqual(resolver.classify("pathlib.Path"), "stdlib")

    def test_classifies_builtin(self) -> None:
        resolver = Resolver(project_roots={"pkg"})
        self.assertEqual(resolver.classify("len"), "builtin")
        self.assertEqual(resolver.classify("print"), "builtin")

    def test_classifies_external(self) -> None:
        resolver = Resolver(project_roots={"pkg"})
        self.assertEqual(resolver.classify("requests"), "external")
        self.assertEqual(resolver.classify("numpy.array"), "external")


if __name__ == "__main__":
    unittest.main()
