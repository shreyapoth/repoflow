# Blueprint queue

Ordered backlog of goals to run through the workflow after you agree on a split. **Edit freely**—merge, reorder, rename, or delete rows when you change your mind.

Each goal file lives under **`blueprint/<goal-id>/`** (see `blueprint-repository/blueprint-repository-layout.md`).

## Status legend

- `[active]` currently being worked
- `[queued]` waiting in backlog
- `[iteration]` needs another execution pass
- `[done]` completed and reviewed

## Current goal

**none** — all queued goals are marked complete

## Queue

| Goal ID | Status | Notes |
|---------|--------|-------|
| python-flow-navigation-001 | `[done]` | Pick entry function → graph/tree → inspect nodes (no AI summaries) |
| python-flow-ui-001 | `[done]` | Local browser UI for interactive graph navigation and code inspection |
| repoflow-api-layer-001 | `[done]` | Core API layer to expose RepoFlow analysis, navigation, and related project data |

