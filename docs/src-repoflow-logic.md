# `src/repoflow` backend logic choices

This document describes the **current** logic implemented in `src/repoflow` (and only that package layer).

## Scope

- Input: a project root path.
- Output: in-memory analysis artifacts:
  - definition nodes
  - call edges
  - syntax diagnostics
  - external-call diagnostics
- No HTTP/API behavior is defined here.

## 1) File discovery (`discovery.py`)

- Uses `iter_python_files(root)` to walk only under the provided root.
- Includes only files ending with `.py`.
- Uses `os.walk(..., topdown=True, followlinks=False)`.
- Prunes common non-source dirs:
  - `.git`, `.eggs`, `.mypy_cache`, `.pytest_cache`, `.ruff_cache`, `.tox`, `.venv`, `__pycache__`, `build`, `dist`, `node_modules`, `venv`, and `*.egg-info`.
- Sorts directories and file names for deterministic ordering.
- To avoid issues with symlinks or unexpected paths, we only keep files that resolve inside the project root (via relative_to(root)); anything else gets skipped.”

## 2) Parsing strategy (`parse_batch.py`)

- Each file is parsed independently with `ast.parse`.
- Encoding is UTF-8.
- Parse failures do not stop analysis:
  - failed file is omitted from AST map
  - a `SyntaxErrorDiagnostic(path, message)` is recorded
  - analysis continues for remaining files

## 3) Module naming and import indexing (`imports.py`)

- Path-to-module conversion (`_module_name_for_path`):
  - resolves path relative to project root
  - strips leading `src/` when present
  - maps `__init__.py` to package module name
  - otherwise uses file stem
- Project roots (`infer_project_roots`) are top-level module segments from discovered files.
- `build_import_index` records import bindings per module with:
  - binding name (`asname` when present)
  - kind: `import` or `from`
  - raw import text
  - `resolved_module` if it can be mapped to a known project module
  - `is_project` boolean (`resolved_module is not None`)

## 4) Definition extraction (`definitions.py`)

- Walks AST with `_DefinitionCollector`.
- Emits `DefinitionNode` for:
  - module
  - class
  - function / async function
  - lambda (named `<lambda1>`, `<lambda2>`, ...)
- Qualname policy:
  - module node qualname is exactly module name
  - nested qualnames are `module.scope.name`
- Node identity:
  - `node_id = "node:" + sha1(kind|file|qualname|lineno|col)[:16]`
- Captures source snippet using `ast.get_source_segment` when available.
- Returns:
  - `definitions: dict[node_id, DefinitionNode]`
  - `ast_maps: dict[path, dict[id(ast_node), node_id]]`

## 5) Symbol classification (`resolver.py`)

- Classifies names into one of:
  - `project`
  - `builtin`
  - `stdlib`
  - `external`
- Decision order in `classify`:
  1. project root match
  2. builtin name
  3. stdlib module
  4. external
- Stdlib set comes from `sys.stdlib_module_names` plus fallback names (`ast`, `collections`, `json`, `os`, `pathlib`, `re`, `sys`, `typing`).

## 6) Call-edge extraction (`edges_calls.py`)

- Tracks scope stack by node id, starting at module node id.
- Records calls only for:
  - `Name(...)`
  - `Name.attr(...)` where receiver is a simple `Name`
- Edge shape:
  - `CallEdge(edge_id, kind="call", from_node_id, to, resolution, lineno)`
  - `edge_id = "edge:" + sha1("call|from|to|lineno")[:16]`
- Resolution behavior:
  - prefer project target when import binding maps to a project module + matching definition exists
  - otherwise try local module qualname (`module.name`)
  - otherwise emit synthetic target: `"{resolution}:{ref}"` (for stdlib/builtin/external)
- Emits `ExternalCallDiagnostic` for unresolved import-call cases.
- If multiple definitions share a qualname, chooses the earliest by `(lineno, node_id)`.

## 7) Graph structure and validation (`graph.py`)

- `GraphBuilder.build_call_graph` builds:
  - `nodes`
  - `edges`
  - `outgoing` adjacency keyed by `from_node_id`
- Synthetic targets are recognized by prefixes:
  - `stdlib:`
  - `builtin:`
  - `external:`
- `CallGraph.validate_references` checks:
  - every `from_node_id` exists in nodes
  - every `to` is either:
    - a known node id, or
    - a valid synthetic target

## 8) Orchestration pipeline 

1. Discover Python files 
2. Read file sources
3. Parse files to create an ast tree. 
4. Initialize a resolver from inferred project roots. The resolver collects all project roots and uses them, together with stdlib and builtin mappings, to resolve imports.
5. Build a mapping from node IDs to definition nodes, and another from file paths to a dictionary[temp id, node id]
6. Extract call edges + external-call diagnostics (`extract_call_edges`)
7. Return `AnalysisOutputs`:
   - `nodes`
   - `edges`
   - `syntax_errors`
   - `external_calls`

## Notes on current shape

- `src/repoflow/__init__.py` currently only exports `__version__`.
- This package currently models a static call graph from project source and does not include dynamic runtime tracing.
