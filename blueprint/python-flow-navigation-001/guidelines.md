# Guidelines

Derived from Phase 1 input (2026-04-19). Source of truth for planning and validation until revised.

## Requirements

1. **Execution surface** — The product is intended to be used a **local browser**; for **this goal**, work is **backend-only** (no browser UI implementation, no hosting setup). The backend should be shaped so a future local browser client and CLI can both use it.
2. **Deployment** — **No hosting** for now; everything runs **on the developer’s machine**.
3. **Workspace** — Implementation for this goal lives in **this repository** (`repoflow` workspace).
4. **Target codebase input** — The user supplies a **path to an existing directory** on disk. There are **no git requirements** and no cloning or fetch steps mandated by the tool and it's specifically for pythong codebases.
5. **Offline** — The backend must **function without network access** (analysis, graph building, serving whatever API the CLI uses for this slice).
6. **Graph depth** — Traversal depth must be **configurable** (including depending on the chosen entry function where that matters). The **maximum** depth means **expand everything** reachable under the chosen rules (no artificial cap below “full expansion” when that mode is selected).

7. **Traversal model** — The backend should be specified as a graph-oriented traversal pipeline: walk the project tree and syntax trees in a **DFS-style** manner to collect files and all definition nodes (modules, classes, functions, nested functions, lambdas), then derive call relationships from those collected artifacts.

8. **Graph representation** — The produced call graph must be represented as a **directed graph** with an **adjacency list** (`from_node -> [outgoing edges]`) in addition to canonical node/edge collections, so traversal and inspection are explicit and deterministic.

9. **Backend output** — The backend returns a **nested JSON** structure (document the shape in `plan.md` / code so CLI and a future browser can rely on it).

10. **What the analysis records** — The analysis must capture **calls** in a way that supports at least: **project calls**, **stdlib calls**, **external calls**, and **builtin calls** (exact field names live in the JSON contract; the intent is full coverage of these categories, not only same-file or project-local edges). **Decorator-specific edges** are **out of scope** for this goal.

11. **Graph edges** — The nested JSON must model relationships as **edges** (not only node metadata), including at minimum **function-call edges** (caller → callee for invocations). For this goal, edges use **`kind`: `"call"`**; distinguishing other relationship kinds (e.g. decorators) is deferred.

12. **Filesystem scope of parsing** — Analysis **only** parses Python files discovered under the user-supplied root via something equivalent to **`iter_python_files(root)`** walking **that folder tree only**. It **must not** open or parse files under **`site-packages`**, and **must not** read **stdlib source trees** on disk. Classification of stdlib/builtins/externals is **logical** (names / resolver rules), not “by reading those files.”

13. **Syntax errors** — If a file fails to parse, **skip** it, **continue** the run, and **may surface a notification** to the user listing (or counting) paths that had syntax errors—**no crash** on bad files.

14. **Unresolvable imports** — If an import cannot be matched to a **known definition** inside the project’s analyzed set, record it under something like **`external_calls`** (or the agreed JSON equivalent) instead of failing.

15. **Resolver behavior for unknown or non-source targets** — For calls that resolve to something **outside** the project’s definition set (including **C extensions** and **missing sources**), the **Resolver** assigns a category (**stdlib**, **external**, or **builtin**) using rules such as **`STDLIB_MODULES`** and **`project_roots`** (exact names as implemented). Entities with **no readable source** use an empty string for source, e.g. **`"source": ""`**.

16. **Nested functions and lambdas** — **Nested functions** (functions defined inside other functions or class bodies) and **lambdas** are **first-class graph nodes** in the nested JSON—same standing as module-level functions for identification, edges, and inspection (subject to the same resolver and `source` rules).


## Constraints

- **Backend-only milestone** — Do not build the browser front end in this goal; do not add deployment/hosting pipelines for public hosting.
- **No git coupling** — Correctness cannot depend on `.git`, remotes, or clone workflows.
- **Offline-first** — No hard dependency on cloud services for core behavior in this goal.
- **No parsing outside the project root** — Do not traverse or parse dependency or standard-library **source trees** on disk; classification uses resolver metadata, not opening those paths.
- **Directed-call-graph contract** — Keep caller→callee orientation explicit; adjacency is outbound from the caller node.

## Scope

**In scope for this goal**

- Backend components: parsing/analysis of Python **only under the given root**, building a **nested JSON** graph with **first-class nodes** for **nested functions** and **lambdas** as well as other callables, **typed call edges** (plus stdlib / external / builtin classification per the contract), configurable depth up to full expansion, exposing behavior the CLI (and later a local browser) can consume.
- Internal analysis flow described as **DFS-oriented collection -> edge extraction -> directed adjacency build**, so implementation and docs align on graph construction semantics.
- CLI usage that exercises the backend for local workflows.

**Out of scope for this goal**

- Hosted deployment, auth, multi-user.
- Browser UI implementation (may follow in a later goal).
- Non-Python languages.
- **Natural-language or AI-generated summaries** of functions (not part of this goal).

## Open questions

Previously open items are **resolved via assumptions** documented in **`plan.md`** (Assumptions section) and logged in **`decisions.md`** — Python **3.10+** for the analyzer, **visited**-based traversal with **no mandatory** caps in v1, **pytest** + fixtures for validation. Revise there if requirements change.

## Goal structure

**Single parent goal** (`python-flow-navigation-001`), no subgoal split for now. The “backend first, UI later” split is **scope within one goal**, not separate queue entries, unless you later decide to track UI as its own goal.
