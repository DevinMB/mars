---
type: process
title: Move jobs and run batches
description: Stateful cross-cluster job move with shared-storage verification, rollback on failure, and restart-safe sequential batches
universe: live
status: verified
consumes: [../objects/pipelines/job.md, ../objects/pipelines/job-run.md, ../objects/execution/target.md, ../objects/execution/shared-storage.md, ../objects/execution/batch-operation.md]
produces: [../objects/pipelines/job.md, ../objects/pipelines/job-run.md, ../objects/execution/batch-operation.md]
verified_at: 2026-12-12
verified_ref: 6041a53
---

# Move jobs and run batches

Moves a [Job](../objects/pipelines/job.md) between two [Target](../objects/execution/target.md) clusters while preserving state via [SharedStorage](../objects/execution/shared-storage.md), either singly (`moves.move`) or as a server-managed [BatchOperation](../objects/execution/batch-operation.md) (`batches.run`).

## Input -> Movement -> Output

Input is a job (or ordered list of jobs) and destination cluster name (for moves). Pre-flight checks verify shared-storage readiness, destination reachability, free task slot, and Flink version compatibility (same or newer). A running job is stopped with a savepoint, repointed to the destination, and resumed from that savepoint; if destination submission fails, MARS immediately repoints it back and resumes it on the source. In a bulk move batch, `BatchWorker` processes jobs sequentially and waits for `batches.healthy()` (`RUNNING` + a completed checkpoint) before advancing.

## Why this shape

Nothing is stopped until pre-flight checks pass. Repointing back to the source synchronously (with no `await` between updating `target_name` and committing) keeps the supervisor from picking up a failed destination run (`moves.py:219-222`). Persisting `BatchOperation.items` on each step lets a console restart mid-deploy resume without re-moving finished jobs or stranding a job stopped mid-move.

## Steps

1. Pre-flight check via `moves._check` and `_shared_dir`: verify `SharedStorage` readiness between source and destination, free slot on destination, and Flink version >= source (`backend/app/moves.py:60-84,119-160`).
2. Guard per-job concurrency with `_moving` set; if job is stopped, verify its restore point is under `shared` and update `job.target_name` (`backend/app/moves.py:170-200`).
3. If active: `stop_with_savepoint` on source (marks `stop_requested_at` first, records `savepoint_bytes`/`savepoint_ms`); verify returned path is under `shared` (`backend/app/moves.py:203-211`, `backend/app/submitter.py:305-362`).
4. Update `job.target_name` to destination and call `submit(..., savepoint_path=savepoint)` on destination; on `SubmissionError`, revert `job.target_name` and resume on source from the same savepoint (`backend/app/moves.py:214-233`).
5. For bulk actions: `batches.create` enforces a single open `BatchOperation`; `BatchWorker` calls `batches.run`, converting any `working` item from a prior crash back to `waiting`, executing each item sequentially, waiting for `batches.healthy()` after moves, and halting move batches on the first failure (`backend/app/batches.py:73-99,114-256`).

## If you change this

- **Hits:**
  - `backend/app/moves.py`, `backend/app/batches.py`, `backend/app/shared_storage.py`, `backend/app/state_estimates.py`
  - `backend/app/submitter.py:305-362` (`stop_with_savepoint` timeout/race behavior)
  - `backend/app/routes/jobs.py:804-832`, `backend/app/routes/batches.py`
  - `frontend/src/components/MoveJob.jsx`, `BulkJobs.jsx`, `RollingUpgrade.jsx`
  - `backend/tests/test_moves.py`, `test_batches.py`, `test_state_estimates.py`, `test_stop_race.py`
- **Does not hit:**
  - `backend/app/portability.py` (moves and batches are runtime operations, not definition exports)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/moves.py` | Single-job move options, pre-flight checks, and rollback logic |
| `backend/app/batches.py` | Persistent sequential batch worker and post-move health gate |
| `backend/app/routes/jobs.py`, `routes/batches.py` | HTTP triggers and status polling |

## See

- Objects: [Job](../objects/pipelines/job.md), [Target](../objects/execution/target.md), [SharedStorage](../objects/execution/shared-storage.md), [BatchOperation](../objects/execution/batch-operation.md)
- Source: [moves.py](../../backend/app/moves.py)
- Batches: [batches.py](../../backend/app/batches.py)
