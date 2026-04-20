"""Definition indexing for parsed Python modules."""

from __future__ import annotations

import ast
import hashlib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DefinitionNode:
    """A callable/type definition captured from project source."""

    node_id: str
    kind: str
    qualname: str
    file: str
    lineno: int
    end_lineno: int | None
    source: str


def _module_name_from_path(path: Path) -> str:
    return path.stem


def _make_node_id(*, kind: str, file: str, qualname: str, lineno: int, col: int) -> str:
    raw = f"{kind}|{file}|{qualname}|{lineno}|{col}"
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()
    return f"node:{digest[:16]}"


class _DefinitionVisitor(ast.NodeVisitor):
    def __init__(self, *, path: Path, source_text: str | None) -> None:
        self.path = path
        self.file = str(path)
        self.source_text = source_text
        self.module_name = _module_name_from_path(path)
        self.scope: list[str] = []
        self._lambda_counter = 0
        self.nodes: list[DefinitionNode] = []

    def index(self, tree: ast.AST) -> list[DefinitionNode]:
        self._append_node(kind="module", name=self.module_name, node=tree)
        self.visit(tree)
        return self.nodes

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._append_node(kind="class", name=node.name, node=node)
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._append_node(kind="function", name=node.name, node=node)
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._append_node(kind="function", name=node.name, node=node)
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self._lambda_counter += 1
        lambda_name = f"<lambda{self._lambda_counter}>"
        self._append_node(kind="lambda", name=lambda_name, node=node)
        self.scope.append(lambda_name)
        self.generic_visit(node)
        self.scope.pop()

    def _append_node(self, *, kind: str, name: str, node: ast.AST) -> None:
        prefix = [self.module_name, *self.scope]
        qualname = ".".join([*prefix, name])
        lineno = int(getattr(node, "lineno", 1))
        col = int(getattr(node, "col_offset", 0))
        end_lineno = getattr(node, "end_lineno", None)
        source = ""
        if self.source_text is not None:
            snippet = ast.get_source_segment(self.source_text, node)
            if snippet is not None:
                source = snippet

        self.nodes.append(
            DefinitionNode(
                node_id=_make_node_id(
                    kind=kind, file=self.file, qualname=qualname, lineno=lineno, col=col
                ),
                kind=kind,
                qualname=qualname,
                file=self.file,
                lineno=lineno,
                end_lineno=end_lineno,
                source=source,
            )
        )


def build_definition_index(
    trees: dict[Path, ast.AST], *, sources: dict[Path, str] | None = None
) -> dict[str, DefinitionNode]:
    """Build a stable node-id keyed index for definitions in parsed trees."""
    definitions: dict[str, DefinitionNode] = {}
    source_map = sources or {}

    for path in sorted(trees.keys()):
        visitor = _DefinitionVisitor(path=path, source_text=source_map.get(path))
        nodes = visitor.index(trees[path])
        
        for node in nodes:
            definitions[node.node_id] = node

    return definitions
