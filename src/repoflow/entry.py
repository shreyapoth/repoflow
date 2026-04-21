"""Resolve a user-supplied entry name to a definition ``node_id`` (or ambiguity / not found)."""

from __future__ import annotations

from dataclasses import dataclass

from repoflow.definitions import DefinitionNode

_ENTRY_KINDS: frozenset[str] = frozenset({"function", "lambda"})


@dataclass(frozen=True)
class AmbiguousEntryMatch:
    """One candidate when the same qualname matches multiple definitions."""

    node_id: str
    qualname: str
    file: str
    lineno: int


@dataclass(frozen=True)
class EntryResolution:
    """Structured ``entry`` block aligned with the v1 JSON contract."""

    name: str
    node_id: str | None
    ambiguous_matches: tuple[AmbiguousEntryMatch, ...]

    @property
    def is_unique(self) -> bool:
        return self.node_id is not None and not self.ambiguous_matches

    @property
    def is_ambiguous(self) -> bool:
        return bool(self.ambiguous_matches)

    @property
    def is_not_found(self) -> bool:
        return self.node_id is None and not self.ambiguous_matches


def resolve_entry(name: str, nodes: dict[str, DefinitionNode]) -> EntryResolution:
    """
    Match **exact** ``qualname`` against project nodes (``function`` and ``lambda`` only).

    - **One** match → ``node_id`` set, ``ambiguous_matches`` empty.
    - **Multiple** matches → ``node_id`` is ``None``, ``ambiguous_matches`` lists each candidate
      (for ``file:lineno`` style reporting).
    - **Zero** matches → ``node_id`` is ``None``, ``ambiguous_matches`` empty.
    """
    eligible = [n for n in nodes.values() if n.kind in _ENTRY_KINDS]
    matches = [n for n in eligible if n.qualname == name]

    if len(matches) == 1:
        m = matches[0]
        return EntryResolution(name=name, node_id=m.node_id, ambiguous_matches=())

    if len(matches) > 1:
        ambiguous = tuple(
            AmbiguousEntryMatch(
                node_id=n.node_id,
                qualname=n.qualname,
                file=n.file,
                lineno=n.lineno,
            )
            for n in sorted(matches, key=lambda x: (x.file, x.lineno, x.node_id))
        )
        return EntryResolution(name=name, node_id=None, ambiguous_matches=ambiguous)

    return EntryResolution(name=name, node_id=None, ambiguous_matches=())
