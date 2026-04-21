# repoflow

Python call-graph analysis: runs locally, offline, and emits nested JSON for CLI and future UI consumers.

**Design intent** lives in the Construct blueprint for goal `python-flow-navigation-001` (see your repo’s blueprint docs if present).

## Requirements

- **Python 3.10+** (see `pyproject.toml`). This repo pins **3.12** in `.python-version` for [`uv`](https://docs.astral.sh/uv/).

## Install (development)

**Recommended (macOS/Linux, no system Python upgrade needed):** use [`uv`](https://docs.astral.sh/uv/) to install Python and a venv in the project.

```bash
# One-time: install uv (adds ~/.local/bin — put it on your PATH)
curl -LsSf https://astral.sh/uv/install.sh | sh
source ~/.local/bin/env   # or restart the shell

cd /path/to/repoflow
uv python install 3.12    # downloads CPython if missing
uv venv                   # uses .python-version (3.12)
source .venv/bin/activate
uv pip install -e ".[dev]"
python -m pytest tests/
```

**If you already have Python 3.10+ on your PATH:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

**Fallback** (no install): from the repo root, `PYTHONPATH=src python3 -m unittest discover -s tests -v` (uses whatever `python3` is; may fail if `<3.10`).

## CLI

After an editable install, the `repoflow` script is on your `PATH`. Without install, use `PYTHONPATH=src python -m repoflow`.

Analyze every `*.py` file under `--root`, resolve an entry **function or lambda** by **exact qualname**, BFS-slice the call graph (optional `--depth`), and print **nested JSON** (v1 contract) to stdout or `--out`.

```bash
# From repo root with venv activated (or PYTHONPATH=src):
repoflow --root /path/to/project --function mypkg.submod.handler --depth 2

# Full expansion from entry (omit --depth so JSON depth_limit is null):
repoflow --root ./tests/fixtures --function sample_pkg.linear.step_a --out graph.json
```

**Exit codes:** `0` success; `1` run error (bad `--root`, I/O, or internal graph validation failure); `2` **ambiguous** qualname (several definitions match—see `entry.ambiguous_matches` as `file:lineno` strings); `3` **not found** (no matching function/lambda). On `2`/`3` the tool still prints JSON with an empty `nodes` object so callers can inspect `entry` and `diagnostics`.

**Name matching:** `--function` / `--name` must match a indexed definition’s `qualname` exactly (e.g. `sample_pkg.linear.step_a`). Module and class nodes are not valid entry targets.

## JSON (overview)

Top-level keys include `schema_version` (`"1"`), `project_root`, `entry` (`name`, `node_id`, `ambiguous_matches`), `depth_limit` (`null` or an integer), `nodes` (id → metadata including `qualname`, `file`, `lineno`, `source`), `edges` (call edges with `resolution`: `project`, `stdlib`, `builtin`, or `external`), and `diagnostics` (`syntax_errors`, `external_calls`). The CLI’s slice includes only nodes and edges reachable from the entry under the depth rule; diagnostics reflect the whole analyzed tree.

## Limitations

- **Python 3.10+** for this tool; analyzed code must parse under the interpreter you run (newer syntax than your runtime may fail per file with a syntax diagnostic).
- **No browser UI** in this milestone—JSON only, for local tools and a future client.
- Analysis reads **only** files under `--root` (no `site-packages` or stdlib **source** traversal); stdlib/external/builtin calls are classified by name, not by opening those libraries on disk.
- **Decorator call edges** and AI-generated summaries are **out of scope** for the current contract.
