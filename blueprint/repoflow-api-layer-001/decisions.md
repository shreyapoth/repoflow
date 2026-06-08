# Decisions

## 2026-04-21

### Keep API routes unversioned for this phase

- **Decision**: Do not introduce `/api/v1/...` right now; keep the existing unversioned local route style for this goal.
- **Why**: This keeps iteration speed high while the contract is being finalized for local consumers.

### API layer behavior contract

- **Decision**: The API layer is a local JSON service that validates `root` and `file`, reuses cached full-project analysis per resolved root, returns file lists and file-scoped graph documents, and never mutates source files.
- **Why**: This aligns with local-first usage and isolates transport concerns from analysis internals.

### Cache lifecycle and invalidation policy

- **Decision**: The service keeps an in-memory map from normalized project path to computed analysis result.
- **Decision**: On graph requests, normalize path -> reuse cached analysis if present -> otherwise run full analysis once and store it.
- **Decision**: Provide an endpoint that clears cache for one specific project path.
- **Decision**: Cache is process-local only: restart drops cache, no disk persistence, no TTL/expiry timer, and no automatic invalidation when source files change.
- **Why**: Keeps behavior explicit, predictable, and simple for local development workflows.

### File graph top-level schema for v1

- **Decision**: Use `schema_version = "file_graph_v1"` and the following top-level keys: `project_root`, `file`, `functions`, `internal_edges`, `inbound_edges`, `outbound_edges`, `adjacency`, `diagnostics` (`syntax_errors`, `external_calls`).
- **Why**: Provides a stable contract for both CLI and future UI consumption.

### File graph item and adjacency shapes

- **Decision**: `functions[]` items include `node_id`, `qualname`, `lineno`, `end_lineno`.
- **Decision**: edge rows include `from`, `to`, `resolution`, `lineno` (`from`/`to` use qualname label with fallback to raw id/ref).
- **Decision**: `adjacency` is keyed by function qualname with `internal`, `outbound`, and `inbound` buckets.
- **Why**: Locks client-facing shape so consumers can rely on consistent parsing and display behavior.
