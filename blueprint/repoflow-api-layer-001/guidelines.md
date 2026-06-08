# Guidelines

Derived from Phase 1 input (2026-04-16). Source of truth for planning and validation until revised.

## Requirements

1. **Primary objective** — Provide a dedicated local API layer that exposes RepoFlow analysis and navigation data through stable, documented request/response contracts.
2. **Consumer compatibility** — The API must support current and near-term consumers (CLI and local UI) without exposing internal pipeline details.
3. **Project input model** — Clients provide request parameters including `root` (project root) and `file` (relative file path for file-scoped graph requests).
4. **Validation** — The API must validate request params (`root`, `file`) and return explicit client-facing errors for invalid inputs.
5. **Cache behavior** — The API reuses cached full-project analysis keyed by resolved project root to avoid repeating full analysis work.
6. **Read-only guarantee** — The API layer never mutates project source files; it is strictly read/analyze/serve.
7. **Data exposure** — Endpoints expose file lists and file-scoped graph documents as JSON.
8. **File graph contract** — File graph responses must follow a documented top-level schema with stable key names and semantics.
9. **Deterministic responses** — For unchanged inputs, API responses should be stable in ordering and field semantics where practical.
10. **Error behavior** — Invalid inputs and partial analysis failures must return actionable API errors/diagnostics, not opaque failures.
11. **Local-first runtime** — The API layer is designed for local development usage; no cloud service dependency for core functionality.
12. **Separation of concerns** — Keep transport/API responsibilities separate from analysis graph-building logic so backend internals remain testable and reusable.
13. **Cache lifecycle** — Cache is process-local in-memory state only: no disk persistence, no TTL/expiry, no automatic invalidation on file changes, and process restart clears all cache entries.
14. **Cache control endpoint** — Provide an endpoint to clear stored analysis for one specific normalized project path.

## Constraints

- **No hosted deployment requirement** in this goal; local execution is the default operating mode.
- **No auth/multi-tenant complexity** in this phase unless explicitly requested later.
- **No new frontend implementation** bundled into this goal; this goal defines and serves the API surface.
- **Language/domain scope** remains Python-analysis-oriented RepoFlow data for this iteration.
- **Unversioned routes for now**: keep routes unversioned in this iteration.
- **Backward-safe evolution**: contract changes should still be explicit to avoid breaking consumers, even before formal route versioning.
- **No persistence/invalidation subsystem** in this phase: do not add background watchers, expiry jobs, or on-disk cache snapshots.

## Scope

**In scope**

- Define and implement the core API routes for analysis and flow/navigation data access.
- Standardize response schemas for primary API outputs and error payloads.
- Add minimal validation and normalization for request parameters.
- Reuse per-root full-project analysis cache from the API layer.
- Return file lists and file-scoped graph documents through JSON endpoints.
- Ensure API behavior maps cleanly to existing RepoFlow analysis modules.
- Add or update tests for endpoint behavior, schema expectations, and key failure modes.

**Out of scope**

- Hosted/public deployment architecture, production auth, and rate limiting.
- UI feature work beyond consuming the API contract.
- Major rewrite of core analysis algorithms unrelated to API integration.
- Non-Python code analysis expansion.
- Introducing route versioning (`/api/v1`) in this phase.

## File graph document spec (v1)

Built by `file_call_graph_from_analysis(...)`.

Top-level keys:

- `schema_version`: `"file_graph_v1"`
- `project_root`: resolved absolute root
- `file`: requested relative file string
- `functions`: definitions in the file (`function` + `lambda` only)
- `internal_edges`: calls where caller and callee are both in-file
- `inbound_edges`: calls from out-of-file into in-file nodes
- `outbound_edges`: calls from in-file nodes to out-of-file targets
- `adjacency`: per in-file function buckets
- `diagnostics`:
  - `syntax_errors`
  - `external_calls`

Function item shape (`functions[]`):

- `node_id`
- `qualname`
- `lineno`
- `end_lineno`

Edge row shape (`internal_edges[]`, `inbound_edges[]`, `outbound_edges[]`):

- `from` (qualname label fallback to raw id/ref)
- `to` (qualname label fallback to raw id/ref)
- `resolution`
- `lineno`
- Optional on **`outbound_edges[]` only:** `to_kind` — when `to` resolves to a project definition, the analyzer’s kind (`function`, `class`, `lambda`, `module`, …); omitted for stdlib/builtin/external synthetic `to` values.

Adjacency shape:

```json
{
  "<function-qualname>": {
    "internal": [{ "to": "...", "resolution": "...", "lineno": 12 }],
    "outbound": [{ "to": "...", "resolution": "...", "lineno": 20 }],
    "inbound": [{ "from": "...", "resolution": "...", "lineno": 8 }]
  }
}
```

## Open questions

None currently.

## Goal structure

Single parent goal (`repoflow-api-layer-001`) with no subgoal split yet.
