"""BFS subgraph slice from an entry node (depth-limited or full expansion)."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from repoflow.edges_calls import CallEdge
from repoflow.graph import CallGraph, is_synthetic_target


@dataclass(frozen=True)
class SubgraphSlice:
    """Reachable project ``node_id``s and call edges that belong in the slice."""

    node_ids: frozenset[str]
    edges: tuple[CallEdge, ...]


def extract_subgraph_bfs(
    graph: CallGraph,
    entry_node_id: str,
    depth_limit: int | None,
) -> SubgraphSlice:
    """
    Walk outgoing **project** call edges from ``entry_node_id`` using BFS.

    - ``depth_limit`` ``None`` — expand until no new project nodes (``visited`` breaks cycles).
    - ``depth_limit`` ``N >= 0`` — include nodes at hop distance **≤ N** from the entry
      (entry is distance **0**). Edges included when ``from`` is in the slice and ``to`` is
      another slice node or a **synthetic** callee ref.
    """
    if entry_node_id not in graph.nodes:
        return SubgraphSlice(node_ids=frozenset(), edges=())

    queue: deque[tuple[str, int]] = deque([(entry_node_id, 0)])
    visited_depth: dict[str, int] = {entry_node_id: 0}

    while queue:
        u, d = queue.popleft()
        for edge in graph.outgoing.get(u, ()):
            if edge.to not in graph.nodes:
                continue
            nd = d + 1
            if depth_limit is not None and nd > depth_limit:
                continue
            v = edge.to
            if v in visited_depth:
                continue
            visited_depth[v] = nd
            queue.append((v, nd))

    reachable = frozenset(visited_depth.keys())

    slice_edges: list[CallEdge] = []
    for edge in graph.edges:
        if edge.from_node_id not in reachable:
            continue
        if edge.to in reachable:
            slice_edges.append(edge)
        elif is_synthetic_target(edge.to):
            slice_edges.append(edge)

    return SubgraphSlice(node_ids=reachable, edges=tuple(slice_edges))
