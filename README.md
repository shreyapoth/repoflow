# repoflow

Python call/decorator graph analysis: runs locally, offline, and emits nested JSON for CLI and future UI consumers.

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

## Status

Early scaffolding; CLI and graph pipeline are built incrementally per the approved plan.
