# Guidelines

Derived from Phase 1 input (2026-04-20). Source of truth for planning and validation until revised.

## Requirements

1. **Execution surface** — Provide a local browser UI for exploring per-file call graphs.
2. **Runtime/deployment** — Run locally via Vite (`frontend/`); no hosted deployment in this goal.
3. **Stack** — Use React + Vite + React Flow in the existing `frontend/` project.
4. **Backend integration** — UI loads data from unversioned local API endpoints: `/files`, `/file-graph`, and `/invalidate`.
5. **Data contract** — Graph rendering expects `file_graph_v1` documents from `/file-graph`.
6. **Project workflow** — User flow is: enter project root -> list Python files -> choose file -> load file graph.
7. **Graph interaction** — Support pan/zoom, node selection, path highlight around selected node, and optional minimap.
8. **Filtering** — Support outbound edge visibility and resolution filters (`project`, `external`, `builtin`, `stdlib`).
9. **Node inspection** — Selecting a node surfaces metadata and adjacency buckets (internal/outbound/inbound) in the drawer.
10. **Search/navigation** — Include keyboard-driven search palette for files and symbols (`Cmd/Ctrl+K`), plus quick export menu (`Cmd/Ctrl+M`).
11. **Export** — Support graph export to SVG and PNG from the UI.
12. **Read-only behavior** — UI does not mutate project source files; it reads API responses and renders graph state.

## Behavioral logic (intended UX semantics)

### Project and file loading flow

- Entering a new `projectRoot` is treated as a context switch: clear selected file and current graph document before loading fresh data.
- `List files` calls `/files?root=...`; success replaces the file list and failure surfaces an inline error status.
- Selecting a file updates selection state only; graph loading is explicit via `Load file graph` to avoid noisy auto-fetch behavior.
- `Load file graph` calls `/file-graph?root=...&file=...`; on success, graph state is replaced atomically with the returned `file_graph_v1`.

### Selection and inspector behavior

- Node selection is single-select.
- On first graph load (or when current selection disappears), auto-select a root-ish node (`depth == 0`) when available, otherwise first node.
- Selecting a node:
  - focuses/highlights graph path context,
  - switches drawer to Node tab,
  - and opens the drawer if closed.
- Node inspector content is adjacency-driven (`internal`, `outbound`, `inbound`) and should degrade to explicit empty states when buckets are empty.

### Graph filtering rules

- `Show outbound` controls whether outbound edges/targets are included in the rendered graph model at all.
- Resolution filters (`project`, `external`, `builtin`, `stdlib`) apply only when outbound rendering is enabled.
- Internal in-file edges remain visible independent of outbound filter toggles.
- Filter updates must be pure view-state transforms over loaded graph data (no refetch required).

### Search and keyboard model

- `Cmd/Ctrl+K` toggles search palette visibility.
- Search indexes both visible graph nodes and available file paths, with tokenized matching and deterministic ranking.
- Picking a file result loads that file’s graph; picking a symbol result selects/focuses its node.
- `Escape` closes transient overlays (search palette, export menu).

### Export and cache controls

- Export actions are enabled only when a non-empty graph is loaded.
- SVG/PNG exports operate on current rendered graph state (including current filters/selection context).
- Cache clear action calls `/invalidate?root=...`; success shows a status message and does not implicitly reload graph data.

### Error and status model

- API failures should surface user-readable messages in drawer status pills without crashing the app shell.
- Loading states are explicit and per-action (`listing files`, `loading graph`) to avoid ambiguous spinner behavior.
- Success state should indicate when graph data is ready after a completed load.

## Visual and highlighting guidelines

### Overall look and layout

- UI should use a dark, high-contrast, cinematic theme with soft gradients and subtle glass-like surfaces for drawers/overlays.
- Main layout should be full-viewport graph canvas with:
  - left control drawer (project + node tabs),
  - top-right utility actions (search/export),
  - graph legend and optional minimap on canvas.
- Typography should prioritize readability for code-centric labels (`qualname`, file paths, edge context), with compact metadata styling.

### Node presentation

- Nodes render as card-like elements with clear hierarchy cues:
  - role badge (root/function/helper/class/entrypoint/cluster),
  - title/qualname label,
  - compact metadata (depth/child-count/summary).
- Root or root-ish nodes should have stronger visual emphasis than regular nodes.
- Selected node should be visually distinct via stronger border/glow and slightly increased scale.
- Non-selected nodes should dim when a selection exists, except path-related context nodes.

### Edge and arrow treatment

- All edges should be directed and end with visible arrowheads.
- Base (non-active) edges should remain visible but muted.
- Active path edges (ancestor path + immediate child edges of selected node) should:
  - increase stroke brightness and width,
  - use stronger glow/drop-shadow,
  - optionally animate for emphasis.
- When selection is active, non-path edges should reduce opacity to improve focus.
- Arrowhead color should follow edge emphasis (active arrows brighter than inactive arrows).

### Path and context highlighting

- Selecting a node should highlight:
  - lineage path from selected node to root via inbound parents,
  - immediate outbound edges from selected node.
- Path-highlight state should drive both node and edge styling consistently.
- Legend should explain node role colors and whether path highlighting is currently active.

### Minimap and navigation visuals

- Minimap visibility is user-toggleable and should reflect node role colors.
- Minimap should remain visually consistent with the main dark theme (bordered surface, subdued background).
- Minimap interactions (click/pan/zoom) should not break selection state.

### Interaction polish and accessibility

- Hover/focus states should be consistent across drawer controls, tabs, list items, and top actions.
- Keyboard-triggered overlays (search/export) should have obvious visual separation from the canvas and clear dismiss affordances.
- Reduced-motion preference should disable non-essential animation/transitions while preserving clarity.

## Constraints

- **Local-only milestone** — Do not add cloud hosting, auth, or multi-user features.
- **No backend rewrite** — Treat `project_api` as the source of truth; UI integrates with existing endpoints.
- **No AI summaries** — Generated explanations are out of scope; the UI focuses on structure and inspection.
- **Python scope** — Input data is produced by Python analysis only.

## Scope

**In scope for this goal**

- `frontend/` local UI run workflow (`npm run dev`, `npm run build`, `npm run preview`).
- Graph visualization for internal and outbound call relationships from `file_graph_v1`.
- Drawer-based controls for project root, file list selection, load action, and cache invalidation.
- Node inspector tab showing selected symbol details and adjacency-based call buckets.
- Search palette and export actions for working with larger graphs.
- Visual usability features: legend, minimap toggle, selection highlighting, loading/error states.
- Keyboard shortcuts for search/export/minimap and escape-to-dismiss overlay behavior.
- Deterministic graph reconstruction from one loaded `file_graph_v1` document plus local filter state.

**Out of scope for this goal**

- Hosted deployment pipeline.
- Real-time collaboration.
- Cross-language graph support.
- AI-generated summaries or recommendations.
- Triggering backend analysis directly from the UI beyond existing API endpoints.

## Open questions

1. Should diagnostics (`syntax_errors`, `external_calls`) be shown as first-class UI panels in this goal or deferred?
2. Should the UI keep using `/invalidate` naming, or adopt a clearer alias while preserving compatibility?
3. Should an explicit performance target (node/edge scale) be defined for the current graph layout strategy?
4. Should file graph loading stay manual (explicit button) or become optional auto-load on file selection behind a preference toggle?

## Goal structure

Single parent goal (`python-flow-ui-001`) with phased UI delivery; subgoals can be created later if implementation scope grows.
