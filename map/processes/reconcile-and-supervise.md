---
type: process
title: Reconcile, supervise, and prune
description: Background tick that syncs Flink run states per cluster, fires cron/supervisor schedules, prunes savepoints, and runs drills
universe: live
status: verified
consumes: [../objects/pipelines/job.md, ../objects/pipelines/job-run.md, ../objects/pipelines/schedule.md, ../objects/execution/target.md]
produces: [../objects/pipelines/job-run.md]
verified_at: 2026-12-12
verified_ref: 6041a53
---

# Reconcile, supervise, and prune

The background `Scheduler` loop keeps MARS's [JobRun](../objects/pipelines/job-run.md) table truthful against every Flink [Target](../objects/execution/target.md), acts on enabled [Schedule](../objects/pipelines/schedule.md) rows, and runs periodic maintenance tasks.

## Input -> Movement -> Output

Input is every enabled `Target`, active `JobRun` rows, and enabled `Schedule` rows. Every 20 seconds, `Scheduler.tick()` reconciles each target's live Flink jobs and latest checkpoint paths, expires stale `SUBMITTING` runs, fires due `cron` or `supervisor` schedules (resuming from `Job.restore_point` when supervising), and triggers due savepoint pruning, restore drills, and update checks. Output is updated `JobRun` states/checkpoints, newly submitted runs, and pruned savepoint markers.

## Why this shape

Reconciling **per target** is mandatory: asking cluster A about a job placed on cluster B returns "no such job" and would falsely mark a healthy job lost (`submitter.py:386-419`). Capturing each run's latest `checkpoint_path` on every reconcile preserves recovery state across a non-HA JobManager restart. Checking `stop_requested_at` prevents the supervisor from restarting a job whose stop-with-savepoint is still finalizing on Flink.

## Steps

1. Started in FastAPI `lifespan` (`backend/app/main.py:94-95,104-105`), running `Scheduler._loop` every `tick_seconds` (default 20 s) (`backend/app/scheduler.py:33-75`).
2. Reconcile each cluster via `Scheduler._reconcile` -> `JobSubmitter.expire_stale_submissions` + `JobSubmitter.refresh_states(db, target_name=...)`, recording live states, restarts, and latest `checkpoint_path` (`backend/app/scheduler.py:79-80,114-135`, `backend/app/submitter.py:365-455`).
3. Evaluate enabled `Schedule` rows via `_should_fire`, skipping jobs with active runs or in-flight `stop_requested_at`; compute `next_fire_at` for `cron` schedules (`backend/app/scheduler.py:82-95,137-167`).
4. Submit due jobs via `_fire`, passing `job.restore_point.path` for supervisor restarts (`backend/app/scheduler.py:96-97,168-210`).
5. Run periodic maintenance if due: `restore_drill.run` (in worker thread), `savepoints.prune` (hourly unless `MARS_SAVEPOINTS_KEEP=0`), and `updates.check` (daily if `MARS_UPDATE_CHECK=true`) (`backend/app/scheduler.py:99-112`).

## If you change this

- **Hits:**
  - `backend/app/scheduler.py`, `backend/app/submitter.py:365-455`, `backend/app/models.py:347-382`
  - `backend/app/savepoints.py`, `backend/app/restore_drill.py`, `backend/app/updates.py`
  - `backend/tests/test_stop_race.py`, `test_restore_point.py`, `test_run_states.py`, `test_savepoints.py`
- **Does not hit:**
  - `backend/app/batches.py` (runs in its own `BatchWorker` asyncio task, separate from `Scheduler`)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/scheduler.py` | Owns the background tick loop and schedule firing |
| `backend/app/submitter.py` | Owns `refresh_states` and `expire_stale_submissions` |
| `backend/app/savepoints.py` | Prunes old savepoints via Flink REST API |

## See

- Objects: [Job](../objects/pipelines/job.md), [JobRun](../objects/pipelines/job-run.md), [Schedule](../objects/pipelines/schedule.md), [Target](../objects/execution/target.md)
- Source: [scheduler.py](../../backend/app/scheduler.py)
- Submitter: [submitter.py](../../backend/app/submitter.py)
