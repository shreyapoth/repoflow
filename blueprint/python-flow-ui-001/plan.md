# Plan — python-flow-ui-001

**Status:** **Phase 3 checklist complete** — updated 2026-04-20.

**Sources:** `goal.md`, `guidelines.md`, `decisions.md`, and user-provided reference UI screenshot.

---

## Assumptions (defaults to unblock execution)

| Topic | Assumption |
|------|------------|
| **UI stack** | Use **React + TypeScript + Vite** for a local web app and **React Flow** for graph rendering/interactions. |
| **Data loading** | v1 supports **JSON file upload** and drag-drop first. Optional “paste JSON” can be added if low effort. No server dependency required for first delivery. |
| **Performance target** | Smooth interaction target for ~**300 nodes / 600 edges** on a typical developer laptop. |
| **Interaction baseline** | Must include pan/zoom, node select/focus, search by qualname, and filters by edge resolution (`project`, `stdlib`, `builtin`, `external`). |
| **Analysis triggering** | v1 **does not** run analysis from UI; it visualizes already-produced JSON from `repoflow`. |

---

## UI shape (from reference)

Deliver an interface with:

1. **Left inspector panel**  
   - “Node Inspector” title and tabs (`Browser`, `Functions`, `Node`) or equivalent sections.
   - Selected-node card showing kind, name, summary metadata (depth, outgoing count, mode).
   - Grouped call buckets for categories (`project`, `stdlib`, `external`, `builtin`).
   - Diagnostics area (`syntax_errors`, `external_calls`).

2. **Center graph canvas**  
   - Dark theme with subtle grid/background.
   - Card-like nodes with badges and call counts.
   - Curved directed edges.
   - Clear selected state and entry/root emphasis.

3. **Top utility controls**  
   - File load button/dropzone.
   - Search input.
   - Filter toggles.
   - “Fit view” / reset controls.

---

## Data mapping (JSON v1 → UI model)

Given JSON:

- `entry.node_id` marks root/entry node state.
- `nodes` map becomes graph node list.
- `edges` array becomes graph edges.
- `edges[].resolution` drives edge color/filter groups.
- `diagnostics.syntax_errors` and `diagnostics.external_calls` populate diagnostics panel.
- `depth_limit` renders “Depth: unlimited” or `Depth: N`.

UI computed fields:

- `children_count` from outgoing edge count.
- `node_type_badge` derived from node `kind` (`function`, `lambda`, `module`, etc.).
- `is_leaf` when no outgoing visible edges.

---

## Proposed implementation layout

Create a frontend package under `ui/`:

- `ui/index.html`
- `ui/package.json`
- `ui/vite.config.ts`
- `ui/src/main.tsx`
- `ui/src/App.tsx`
- `ui/src/types.ts` (JSON contract typings)
- `ui/src/lib/transform.ts` (JSON → React Flow model)
- `ui/src/lib/filters.ts`
- `ui/src/components/GraphCanvas.tsx`
- `ui/src/components/NodeInspector.tsx`
- `ui/src/components/DiagnosticsPanel.tsx`
- `ui/src/components/Toolbar.tsx`
- `ui/src/styles/theme.css`

---

## Validation strategy

- **Unit tests (Vitest):**
  - JSON transform correctness (`nodes`, `edges`, entry highlighting).
  - Filter behavior by `resolution`.
  - Search behavior (qualname matches, empty state).
- **Component tests (React Testing Library):**
  - Node selection updates inspector.
  - Diagnostics rendering from payload.
  - Empty/invalid JSON states.
- **Manual checks:**
  - Load fixture JSON from `repoflow` CLI output.
  - Verify visual parity with reference (left panel + glowing nodes + clear graph navigation).
  - Verify interaction smoothness at target size.

---

## Execution progress

- 2026-04-20: Completed Step 1 (UI scaffold stabilization + Vitest wiring + smoke test; `npm run test` and `npm run build` passing).
- 2026-04-20: Completed Step 2 (JSON v1 TypeScript interfaces + runtime parser guard + parser tests; checks passing).
- 2026-04-20: Completed Step 3 (`transform.ts` JSON→graph model mapping with depth-aware layout and unit tests; checks passing).
- 2026-04-20: Completed Step 4 (React Flow graph canvas with pan/zoom controls, fit-view action, node selection plumbing to app state).
- 2026-04-20: Completed Step 5 (Node Inspector panel with selected-node metadata, source preview, and grouped outgoing-call buckets).
- 2026-04-20: Completed Step 6 (Diagnostics panel for `syntax_errors` and `external_calls`, wired into app shell with tests).
- 2026-04-20: Completed Step 7 (Toolbar controls: JSON file load, search, resolution filters, reset, and fit-view wiring).
- 2026-04-20: Completed Step 8 (Visual polish pass: dark/cinematic styling, highlighted entry nodes, refined toolbar/panel layout).
- 2026-04-20: Completed Step 9 (Fixture-driven integration path using `repoflow-output.json` parse+transform test).
- 2026-04-20: Completed Step 10 (UI README updated with run, usage, verify, and fixture documentation).

---

## Steps

1. **Scaffold UI app** (`ui/` with React + TS + Vite, test setup).  
   *Verified:* `npm run dev` starts locally; `npm run test` runs.

2. **Define schema typings** matching backend JSON v1.  
   *Verified:* type-check passes; sample payload parses.

3. **Implement data transform layer** (`transform.ts`) from JSON to render model.  
   *Verified:* unit tests for edge/node mapping and entry state.

4. **Build graph canvas component** with pan/zoom/select + fit view.  
   *Verified:* sample graph loads and selection events fire.

5. **Build left inspector panel** (selected node, buckets, metadata).  
   *Verified:* selecting nodes updates details and grouped call lists.

6. **Add diagnostics panel/section** for syntax and external call diagnostics.  
   *Verified:* fixtures show expected counts and item details.

7. **Implement toolbar controls** (load JSON, search, filters, reset/fit).  
   *Verified:* controls alter visible graph as expected.

8. **Apply dark visual theme** inspired by the reference screenshot.  
   *Verified:* high contrast readability and selection focus.

9. **Add fixture-based integration test path** for loading `repoflow` output JSON.  
   *Verified:* one golden JSON fixture renders without runtime errors.

10. **Document usage** in UI README section (run app, load data, controls).  
   *Verified:* new developer can run UI from clean clone.

---

## Checklist

1. [x] Scaffold `ui/` app with React+TS+Vite and test tooling.
2. [x] Define TypeScript types for JSON schema v1.
3. [x] Implement JSON-to-graph transform utilities with tests.
4. [x] Implement graph canvas interactions (pan/zoom/select/fit).
5. [x] Implement Node Inspector panel with grouped call categories.
6. [x] Implement diagnostics display (`syntax_errors`, `external_calls`).
7. [x] Implement toolbar (file load, search, filters, reset/fit).
8. [x] Implement dark themed visual styling inspired by reference.
9. [x] Add fixture-driven rendering/integration test.
10. [x] Add UI run/use documentation.
