# Plan — repoflow-api-layer-001

**Status:** Drafted for Phase 3 execution (2026-04-21).

**Sources:** `goal.md`, `guidelines.md`, `decisions.md`.

---

## Assumptions (execution defaults)

These defaults keep execution concrete without reopening Phase 1.

| Topic | Assumption |
|------|------------|
| **Runtime shape** | Continue with current local server style under `project_api/` and keep routes unversioned for this phase. |
| **API payload format** | All endpoints return JSON responses (success and error paths). |
| **Cache storage** | Cache remains module/process-local in memory for the running server process only. |
| **Testing approach** | Use pytest-style API tests and focused unit tests for cache/path normalization and file graph serialization behaviors. |

---

## Approach

Implement an API layer in `project_api/` that provides a stable local JSON contract while reusing existing analysis and resolver logic:

1. Validate and normalize request params (`root`, `file`) before analysis operations.
2. Reuse or compute full-project analysis using an in-memory map keyed by normalized root.
3. Serve file list and file graph endpoints backed by cached analysis.
4. Return `file_graph_v1` documents generated via `file_call_graph_from_analysis(...)`.
5. Expose a targeted cache-clear endpoint for one normalized project root.
6. Keep all operations read-only with respect to project source files.

---

## API contract (phase target)

### Request/validation rules

- `root` is required where analysis context is needed; normalize to resolved absolute path.
- `file` is required for file graph requests and must be a relative path string under the provided root.
- Invalid parameters return structured client errors; do not fall through to internal exceptions.

### Core response artifacts

- **File list response**: deterministic list of Python files for the analyzed root (relative paths).
- **File graph response**: exact `file_graph_v1` shape from guidelines:
  - top-level keys: `schema_version`, `project_root`, `file`, `functions`, `internal_edges`, `inbound_edges`, `outbound_edges`, `adjacency`, `diagnostics`
  - `functions[]`: `node_id`, `qualname`, `lineno`, `end_lineno`
  - edge rows: `from`, `to`, `resolution`, `lineno`
  - adjacency buckets by function qualname: `internal`, `outbound`, `inbound`

### Error payload shape

Use a single JSON error envelope across endpoints, e.g.:

```json
{
  "error": {
    "code": "invalid_request",
    "message": "file must be a relative path under root",
    "details": { "field": "file" }
  }
}
```

Exact codes are implementation-defined but must be consistent and test-covered.

---

## Cache policy implementation plan

1. Normalize incoming root path to a canonical absolute string.
2. Use normalized root as key in in-memory analysis map.
3. On request:
   - hit: reuse stored full-project analysis
   - miss: run full analysis once, store result, then serve
4. Add cache-clear-by-root endpoint:
   - normalize root
   - delete matching entry if present
   - return deterministic success response regardless of prior presence
5. Do not add:
   - disk persistence
   - TTL/expiry
   - background invalidation
   - file watcher based refresh

---

## Execution steps

1. **Centralize request validation**
   - Implement/standardize validation helpers for `root` and `file`.
   - Ensure `file` is relative and rooted within normalized `root`.
   - *Success criteria:* endpoint tests cover missing/invalid/escaping path inputs.

2. **Harden cache key normalization**
   - Ensure all cache operations use one normalization function.
   - Confirm same logical path maps to one cache entry.
   - *Success criteria:* unit tests cover equivalent path variants.

3. **Enforce reuse-or-compute analysis flow**
   - Ensure graph/file endpoints share the same per-root cached full analysis.
   - Avoid duplicate full analysis work on repeated requests.
   - *Success criteria:* tests assert analysis runner call count across repeated same-root requests.

4. **Implement/align file list endpoint**
   - Return deterministic relative file list for requested root.
   - *Success criteria:* response shape and ordering test.

5. **Implement/align file graph endpoint**
   - Build response through `file_call_graph_from_analysis(...)`.
   - Ensure output exactly matches `file_graph_v1` fields and semantics.
   - *Success criteria:* contract test with fixture analysis object and schema assertions.

6. **Align cache-clear endpoint (single root)**
   - Keep existing endpoint and lock its behavior for one normalized project root.
   - *Success criteria:* endpoint test for clear-after-populate and clear-idempotency.

7. **Standardize simple error envelopes**
   - Map validation and runtime failures to consistent `{"error": "<message>"}` payloads.
   - *Success criteria:* tests assert error payload shape and status mapping.

8. **Add regression tests for non-mutation guarantee**
   - Ensure API requests do not write or alter analyzed project files.
   - *Success criteria:* integration test snapshot/hashes unchanged before/after request sequence.

9. **Documentation refresh**
    - Document endpoint behavior and `file_graph_v1` response contract in repo docs/comments where current API docs live.
    - *Success criteria:* docs reference unversioned local routes and cache lifecycle policy.

---

## Validation strategy

- **Unit tests**
  - root normalization and cache-key behavior
  - request param validation (`root`, `file`)
  - `file_graph_v1` shaping helpers (if extracted)
- **API tests**
  - file list success/error paths
  - file graph success/error paths
  - cache hit/miss behavior
  - cache clear endpoint semantics
  - consistent error envelope shape
- **Manual checks**
  - run local server, call endpoints against a small fixture project
  - verify repeat requests are faster/hit cache path
  - restart server and confirm cache is empty

---

## Checklist

1. [x] Implement shared validation for `root`/`file` request params.
2. [x] Standardize root normalization and cache keying.
3. [x] Enforce reuse-or-compute full analysis across relevant endpoints.
4. [x] Align file list endpoint contract and deterministic ordering.
5. [x] Align file graph endpoint output to `file_graph_v1` spec.
6. [x] Align single-root cache-clear endpoint semantics and response shape.
7. [x] Standardize simple JSON error envelope across endpoints.
8. [x] Add tests for cache behavior, endpoint contracts, and read-only guarantee.
9. [x] Update API docs to reflect final local unversioned contract.
