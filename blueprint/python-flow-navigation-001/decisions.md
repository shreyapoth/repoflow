# Decisions

_Decisions made during the workflow will be appended here._

## 2026-04-19

- **Phase 0 approved** — Goal statement in `goal.md` accepted as the intent for `python-flow-navigation-001`; work proceeds to Phase 1 (guidelines).

- **Phase 1 inputs (2026-04-19)** — Local CLI + local browser as eventual surfaces; **no hosting** for now. **This repo** is the implementation workspace. Target code: **any existing directory path** on disk; **no git** required. **This goal: backend only**; **offline-capable**. Graph **depth configurable** per entry; **max depth = full expansion**. Captured in `guidelines.md`.

- **No AI summaries** — Optional explanations/summaries are **removed from the goal** and **out of scope** for this work; focus is structure, navigation, and inspecting source without generated narrative.

- **Backend JSON + resolver rules (2026-04-19)** — Backend returns **nested JSON**. Analysis walks **only** `iter_python_files(root)` under the given directory—**never** `site-packages` or stdlib **source** paths. Capture **stdlib, external, builtin** call channels (see guidelines: **decorator edges out of scope** for this goal); **syntax errors** → skip file, continue, optionally **notify**. Unmatched imports → **`external_calls`** (or equivalent), no crash. Resolver uses **`STDLIB_MODULES`** and **`project_roots`**; non-project targets get **stdlib / external / builtin**; no source → **`"source": ""`**. Reflected in `guidelines.md`.

- **Open questions list** — After resolving only the **AI summaries** thread, **Open questions** had incorrectly been set to _none_ while other topics (Python version, entry format, nested/lambdas, scale limits, testing) were still undecided. **Restored** a numbered open list in `guidelines.md` (2026-04-19).

- **Graph edges** — The output graph must include **edges** for **function calls** (Req 9). **Decorator edges** deferred; v1 focuses on **call** edges. Reflected in `guidelines.md`.

- **Nested functions and lambdas** — Both are **first-class graph nodes** (Req 14), not collapsed into parents or omitted by default.

- **Entry function** — The user **picks** the starting function and **passes its name** into the tool (Req 15). Exact string format and ambiguity handling are left to implementation and `plan.md`.

- **Phase 1 approved (2026-04-19)** — User approved all **guidelines**; work moves to **Phase 2** (plan). Open guideline items (Python version, scale, testing) are **closed with explicit assumptions** documented in `plan.md` (not silent defaults).

- **Subgraph traversal** — BFS/DFS from entry uses a **`visited`** set so nodes are not processed repeatedly; aligns with `plan.md` assumptions for cycles and shared callees.

- **Phase 2 plan approved (2026-04-19)** — User approved **`plan.md`**; execution may proceed under **Phase 3** following the numbered checklist.

## 2026-04-20

- **`Resolver` is a frozen dataclass (2026-04-20)** — Keep `Resolver` **immutable after construction** so classification configuration (`project_roots`, stdlib/builtin name sets) cannot be accidentally mutated mid-run (clearer invariants for downstream graph building). Note: `frozen=True` is **not** for hashability here because the fields include **`set`s** (unhashable); immutability is the primary benefit.

- **Definition index API cleanup (deferred, 2026-04-20)** — `build_definition_index` is a thin wrapper over `build_definition_tables` (definitions-only vs definitions + AST id maps). **After this goal is finished**, if `build_definition_index` is **unused** or **redundant** in the codebase, **consider removing it** and standardizing on one entry point (e.g. only `build_definition_tables`, or a single function with an optional flag) to avoid two names for the same work.

- **Decorator edges out of scope (2026-04-20)** — **Decorator edge extraction** was removed from implementation and **plan**; **guidelines** / **decisions** updated so v1 focuses on **call** edges only. Decorator relationships can be reconsidered in a later goal if needed.
