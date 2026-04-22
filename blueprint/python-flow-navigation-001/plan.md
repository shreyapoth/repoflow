# Plan — python-flow-navigation-001

**Status:** **Approved** for Phase 3 execution (2026-04-19).

**Sources:** `goal.md`, `guidelines.md`, `decisions.md`.

---

## Assumptions (open items from guidelines)

These are planning defaults so execution can proceed without revisiting Phase 1. Change by editing `guidelines.md` + this plan if product direction shifts.

| Topic | Assumption |
|--------|------------|
| **Python version** | The **analyzer** (this repo) targets **Python 3.10+**. Analyzed projects are parsed with `ast.parse`; syntax valid for the interpreter running the tool. “Best effort” if a project uses newer syntax than the runtime (document limitation in CLI help). |
| **Scale / safety** | **Full expansion** means unbounded reachability walk over the **in-memory** graph with a **`visited` node set** so cycles and shared callees do not reprocess work. **No mandatory** max-node or time cap in the first delivery; optional CLI limits may be added later without changing the core contract. |
| **Testing** | **pytest** + small **AST/fixture** tests for discovery, resolver classification, edge extraction, and JSON shape; one **integration** test on a tiny synthetic package under `tests/fixtures/`. |

---

## Approach

Implement a **Python package** in this repository that:

1. Walks **only** `iter_python_files(project_root)` (no `site-packages` / stdlib **source** reads).
2. Builds **ASTs**, collects **syntax errors** per file without aborting the batch.
3. **Indexes** definitions (module, class, function, **nested** function, **lambda**) with stable **node ids** and optional `source` text; empty string when no source.
4. Resolves **imports** to project symbols where possible; otherwise records **`external_calls`** / unresolved references without crashing.
5. Uses a **Resolver** (`STDLIB_MODULES`, `project_roots`, builtin name set) to label non-project targets as **stdlib**, **builtin**, or **external**.
6. Extracts **call** edges as **first-class, typed** edges (decorator relationships are **out of scope** for this goal; see guidelines).
7. Builds a **full** directed graph in memory, then **slices** from the user’s **entry function name** with configurable **depth** (`None` or large sentinel = expand everything reachable); traversal uses **BFS** (or DFS) with **`visited`** so nodes are not expanded repeatedly.
8. Emits **nested JSON** documented below; CLI prints JSON to stdout or writes a file.

**Layout (illustrative):** `src/repoflow/` (or `repoflow/` at repo root) with modules such as `discovery`, `parse_batch`, `definitions`, `imports`, `resolver`, `edges_calls`, `graph`, `subgraph`, `json_schema`, `cli`. Exact filenames are an implementation detail; responsibilities must match guidelines.

---

## JSON contract (v1)

Top-level object (nested structure, versioned):

```json
{
  "schema_version": "1",
  "project_root": "<absolute path string>",
  "entry": { "name": "<user-supplied string>", "node_id": "<id|null>", "ambiguous_matches": [] },
  "depth_limit": null,
  "nodes": { "<node_id>": { "kind": "...", "qualname": "...", "file": "...", "lineno": 0, "end_lineno": null, "source": "" } },
  "edges": [ { "id": "...", "kind": "call", "from": "<node_id>", "to": "<node_id|string ref>", "resolution": "project|stdlib|builtin|external", "lineno": null } ],
  "diagnostics": {
    "syntax_errors": [ { "path": "...", "message": "..." } ],
    "external_calls": [ { "context": "...", "detail": "..." } ]
  }
}
```

**Rules:**

- **`edges[].kind`** — For this goal, **`"call"`** only (decorator edges deferred).
- **`resolution`** — For targets not in `nodes`, `to` may be a synthetic ref string; still set `resolution` per Resolver.
- **`source`** — Empty string when no readable source (Req 13).
- **`entry`** — If the name matches **multiple** project nodes, populate **`ambiguous_matches`** and leave **`node_id`** null; CLI exits non-zero with a clear message (behavior documented in `--help`).

Refine field names in code with a single **`schema_version`** bump if incompatible changes are needed later.

---

## Entry function CLI (concrete default)

- **`--root`** — Directory to analyze (required).
- **`--function`** / **`--name`** — User-supplied **function name** string (required for subgraph mode).
- **`--depth`** — Integer ≥ 0, or **omit** / special value for **unlimited** (full expansion). Map “unlimited” to `depth_limit: null` in JSON.
- **`--out`** — Optional file path; default **stdout**.

**Name matching:** Prefer **exact qualname match** within indexed project nodes; if multiple, report **ambiguous_matches** with `file:lineno` for each. Document in `--help`.

---

## Validation strategy

- **Unit tests:** discovery respects root-only; parser skips bad files and records diagnostics; definition ids for nested defs and lambdas; Resolver labels (stdlib/builtin/external); call vs decorator edge kinds.
- **Integration:** Fixture package with imports, decorators, nested function, lambda, intentional syntax-error file; CLI run produces JSON matching schema; subgraph depth and `visited` behavior verified on a small cyclic example.
- **Manual:** Run CLI against a small real repo path; inspect JSON for plausibility.

---

## Steps

1. **Scaffold** the Python package in this repo (`pyproject.toml`, package dir, optional `pytest` / `ruff` config, `README` stub pointing to blueprint). *Verified:* `python -m pip install -e .` and import package succeed.

2. **Implement `iter_python_files(root)`** — Walk **only** under `root`; yield `*.py` paths; exclude `__pycache__` and other agreed junk. *Verified:* no paths outside `root`; unit test with temp dir.

3. **Parse batch** — For each file, `ast.parse` or record **`syntax_errors`** entry and skip. *Verified:* one bad file does not stop others; diagnostics list populated.

4. **Definition index** — Single AST visitor pass (or per-file) to register **module-level and nested** `def`/`async def`, **lambdas** with stable **node_id**, qualname, file, line range, and **source** excerpt (or empty). *Verified:* golden AST fixture has expected node count and ids.

5. **Import indexing** — Build per-module import map (`from`/`import`) for project-local resolution. *Verified:* resolves same-package and relative imports where possible.

6. **Implement `Resolver`** — `STDLIB_MODULES`, `project_roots`, builtin set; **`classify(name_or_ref)` →** `project | stdlib | builtin | external`; no disk reads outside project. *Verified:* unit table for known stdlib vs external package names.

7. **Call edge extraction** — Visit `ast.Call` (and related) in analyzed project code; resolve callee; append **call** edges with **`kind`: `"call"`** and **`resolution`**. Unresolved imports → **`external_calls`** diagnostics, not crash. *Verified:* fixture edges match expected endpoints.

8. **Assemble `GraphBuilder`** — Merge nodes + edges into a structure suitable for traversal (adjacency from project node ids). *Verified:* invariants: every edge `from`/`to` refer to known nodes or classified external refs.

9. **Entry resolution** — Match user **name** to exactly one **`node_id`** or return **ambiguous** / **not found** with structured `entry` block. *Verified:* unit tests for unique, zero, many matches.

10. **Subgraph extraction** — From `entry.node_id`, **BFS** (recommended) with **`visited`** set; respect **`depth_limit`** (null = unlimited). Include only nodes/edges reachable in the slice. *Verified:* cycle does not infinite-loop; each node expanded once; depth behaves.

11. **JSON renderer** — Serialize nested JSON per contract; **`schema_version`: `"1"`**. *Verified:* round-trip parse; snapshot test on fixture.

12. **CLI** — Wire flags, load graph, slice, print/write JSON; exit codes for success / ambiguous entry / errors. *Verified:* integration test subprocess.

13. **Documentation** — README section: install, CLI examples, schema overview, limitations (Python version, no browser in this goal).

---

## Checklist

1. [x] Scaffold Python package and tooling; verify editable install and import.
2. [x] Implement `iter_python_files(root)` with root-only guarantee; add tests.
3. [x] Implement parse batch with per-file syntax error diagnostics; add tests.
4. [x] Build definition index including nested functions and lambdas; add tests.
5. [x] Build import index for project-local resolution; add tests.
6. [x] Implement Resolver (`STDLIB_MODULES`, `project_roots`, builtins); add tests.
7. [x] Extract call edges with resolution and external_calls handling; add tests.
8. [x] Assemble in-memory graph from nodes and edges; verify references.
9. [x] Resolve entry function name to node(s) with ambiguity handling; add tests.
10. [x] Implement subgraph BFS with `visited` and configurable depth; add tests.
11. [x] Implement JSON renderer matching v1 contract; add snapshot/parse tests.
12. [x] Implement CLI and integration test on fixture package.
13. [x] Write user-facing README for this goal’s deliverable.
