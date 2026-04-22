"""In-memory call graph: nodes + adjacency for traversal."""

from __future__ import annotations

from collections.abc import Iterable

from repoflow.definitions import DefinitionNode
from repoflow.edges_calls import CallEdge


def is_synthetic_target(to_ref: str) -> bool:
    """Targets outside the project graph use ``stdlib:`` / ``builtin:`` / ``external:`` prefixes."""
    if ":" not in to_ref:
        return False
    prefix, _rest = to_ref.split(":", 1)
    return prefix in frozenset({"stdlib", "builtin", "external"})


class CallGraph:
    """Directed graph: definition nodes plus call edges and per-node outgoing lists."""

    def __init__(
        self,
        nodes: dict[str, DefinitionNode],
        edges: tuple[CallEdge, ...],
        outgoing: dict[str, tuple[CallEdge, ...]],
    ) -> None:
        self.nodes = nodes
        self.edges = edges
        self.outgoing = outgoing

    def validate_references(self) -> list[str]:
        """
        Check invariants: every ``from_node_id`` is a known node; every ``to`` is either
        a known ``node_id`` or a classified synthetic reference (stdlib/builtin/external).
        """
        issues: list[str] = []
        known = frozenset(self.nodes.keys())

        for edge in self.edges:
            if edge.from_node_id not in known:
                issues.append(
                    f"{edge.edge_id}: from_node_id {edge.from_node_id!r} not in nodes"
                )
            if edge.to in known:
                continue
            if is_synthetic_target(edge.to):
                continue
            if edge.to.startswith("node:"):
                issues.append(
                    f"{edge.edge_id}: project target {edge.to!r} not in nodes "
                    f"(resolution={edge.resolution!r})"
                )
            else:
                issues.append(
                    f"{edge.edge_id}: to {edge.to!r} is not a known node_id or synthetic ref"
                )

        return issues


class GraphBuilder:
    """Build a :class:`CallGraph` from indexed definitions and extracted call edges."""

    @staticmethod
    def build_call_graph(
        nodes: dict[str, DefinitionNode],
        edges: Iterable[CallEdge],
    ) -> CallGraph:
        edge_list = tuple(edges)
        outgoing_lists: dict[str, list[CallEdge]] = {}
        for edge in edge_list:
            outgoing_lists.setdefault(edge.from_node_id, []).append(edge)

        outgoing: dict[str, tuple[CallEdge, ...]] = {
            node_id: tuple(es) for node_id, es in outgoing_lists.items()
        }
        return CallGraph(
            nodes=dict(nodes),
            edges=edge_list,
            outgoing=outgoing,
        )
