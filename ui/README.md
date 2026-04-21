# Repoflow UI

Local browser UI for exploring `repoflow` function call graph output (`schema_version: "1"`).

## Run locally

```bash
cd ui
npm install
npm run dev
```

Open the local Vite URL (typically `http://localhost:5173`).

## Usage

- **Load JSON**: click `Load JSON` and choose a `repoflow` JSON output file.
- **Navigate**: pan/zoom the graph canvas and click nodes to inspect details.
- **Inspect**: left panel shows selected node metadata, source, and outgoing call buckets.
- **Diagnostics**: syntax and external-call diagnostics render under inspector.
- **Filter/Search**:
  - search by function qualname using the toolbar search input,
  - toggle edge-resolution categories (`project`, `stdlib`, `builtin`, `external`),
  - reset filters or trigger fit-view from the toolbar.

## Verify

```bash
npm run test
npm run build
```

## Fixtures

- `src/fixtures/sampleAnalysis.ts` provides in-app demo data.
- `src/fixtures/repoflow-output.json` is a fixture used in tests to validate parse+render integration.
