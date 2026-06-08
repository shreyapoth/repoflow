# Decisions

_Decisions made during the workflow will be appended here._

## 2026-04-16

- **Phase 0 approved** — Goal statement in `goal.md` accepted for `python-flow-ui-001`; workflow proceeds to Phase 1 (guidelines).

- **Phase 1 baseline captured** — This goal delivers a **local browser UI** for the existing Python call-graph backend output. It is **local-only**, **offline-capable**, and uses the current nested JSON contract as the integration boundary.

- **No AI summaries in UI scope** — The UI focuses on graph navigation and code inspection; generated summaries remain out of scope.

- **Phase 2 plan drafted** — Added `plan.md` for `python-flow-ui-001` with explicit assumptions to close Phase 1 open questions: React+TS+Vite + React Flow, file-upload JSON loading, baseline interaction set (pan/zoom/select/search/filter), local-only/offline behavior, and no UI-triggered re-analysis in v1.
