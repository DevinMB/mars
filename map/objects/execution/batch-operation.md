---
type: object
title: BatchOperation (Bulk action)
description: Server-managed sequential bulk move, stop, or resume operation that survives browser close and console restart
cluster: execution
universe: live
status: verified
entity: backend/app/models.py
verified_at: 2026-12-12
verified_ref: 6041a53
---

# BatchOperation (Bulk action)

Product UI calls this a **Bulk action** (and uses it to drive **Upgrade one cluster at a time**); code and DB store it as `BatchOperation` (`batch_operations` table, `/api/batches`).

## Why this shape

Moving all jobs off a cluster during maintenance cannot depend on a browser tab staying open. Persisting the batch row and running it in `BatchWorker` (started during FastAPI lifespan) lets anyone watch progress and lets a restarted console resume an interrupted batch by inspecting each job's live state rather than trusting stale plan state.

## Shape

- `id`, `kind` (`"move"` | `"stop"` | `"resume"`), `cluster` (destination [Target](target.md) name for moves), `status` (`"running"` | `"stopping"` | `"done"` | `"failed"` | `"stopped"`).
- `items` (JSON list of `{job, was_running, status, note}` rewritten on each step), `options` (JSON dict, e.g., `{"native": true}`), `created_by`, `finished_at`.
- Strictly one open batch (`status in ("running", "stopping")`) at a time (`batches.py:62-78`).
- A `move` batch halts on the first job failure and waits for health (`RUNNING` + a post-start completed checkpoint) between jobs; `stop` and `resume` continue past per-job failures.

Citations: `backend/app/models.py:497-520`, `backend/app/batches.py:37-313`, `backend/app/main.py:96-103`.

## Connected to

- **owns:** none
- **owned-by:** none (singleton open batch enforced in `batches.create`)
- **joins:** [Job](../pipelines/job.md) by name in `items`; [Target](target.md) by `cluster` name
- **looks-like-but-is-not:** [JobRun](../pipelines/job-run.md) (one job execution, whereas `BatchOperation` coordinates several jobs)

## If you change this

- **Hits:**
  - `backend/app/batches.py` (`create`, `healthy`, `run`, `BatchWorker`)
  - `backend/app/moves.py` (called for each moved job)
  - `backend/app/routes/batches.py`, `backend/app/main.py:96-103`
  - `frontend/src/components/BulkJobs.jsx`, `frontend/src/components/RollingUpgrade.jsx`
  - `backend/tests/test_batches.py`
- **Does not hit:**
  - `backend/app/portability.py` (operational runtime state, never exported)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/batches.py` | Creates, executes, health-checks, and recovers batches |
| `backend/app/routes/batches.py` | Start, inspect latest/by-id, and request stop |
| `frontend/src/components/BulkJobs.jsx`, `RollingUpgrade.jsx` | Initiates and polls batch progress |

## See

- Source: [models.py](../../../backend/app/models.py)
- Worker: [batches.py](../../../backend/app/batches.py)
- Routes: [batches.py](../../../backend/app/routes/batches.py)
