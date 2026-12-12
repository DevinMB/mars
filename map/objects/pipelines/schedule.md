---
type: object
title: Schedule
description: Per-job cron or supervisor automation rule evaluated by the background Scheduler
cluster: pipelines
universe: live
status: verified
entity: backend/app/models.py
verified_at: 2026-12-12
verified_ref: 6041a53
---

# Schedule

A 1:1 automation policy attached to a [Job](job.md) (`schedules` table) supporting either `cron` (periodic batch runs) or `supervisor` (restart streaming jobs after failure).

## Why this shape

Flink restarts individual failed tasks inside a job, but once a job exhausts its restart strategy it stays dead. Putting `supervisor` and `cron` in one `Schedule` row lets the single background `Scheduler` reconcile cluster state first and then act on due jobs without ever launching a duplicate active run.

## Shape

- `job_id` (unique FK `jobs.id` cascade), `mode` (`ScheduleMode`: `cron` | `supervisor`), `cron_expr` (validated with `croniter`), `timezone_name` (IANA `ZoneInfo`, default `"UTC"`), `enabled`, `last_fire_at`, `next_fire_at`.
- Evaluated every tick (default 20 s) in `Scheduler.tick()` after `_reconcile()`.

Citations: `backend/app/models.py:61-66`, `backend/app/models.py:461-476`, `backend/app/scheduler.py:77-167`.

## Connected to

- **owns:** none
- **owned-by:** [Job](job.md) (1:1 via `job_id`)
- **joins:** [JobRun](job-run.md) (checks active runs and `stop_requested_at` before firing; resumes from `Job.restore_point`)
- **looks-like-but-is-not:** `MARS_RESTORE_DRILL_SCHEDULE` in `settings.py` (an env-configured cron expression for backup restore drills, not a `schedules` row)

## If you change this

- **Hits:**
  - `backend/app/scheduler.py` (`_should_fire`, `_fire`, `_next_fire`)
  - `backend/app/routes/jobs.py:1001-1055` (`PUT`/`DELETE /api/jobs/{name}/schedule`)
  - `backend/app/portability.py:105-120` (validates and imports/exports schedules)
  - `backend/tests/test_stop_race.py`, `backend/tests/test_import_safety.py`
- **Does not hit:**
  - `backend/app/batches.py` (bulk actions are driven by `BatchOperation`, not `Schedule`)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/scheduler.py` | Evaluates due schedules and triggers submissions |
| `backend/app/routes/jobs.py` | Sets and clears schedules |
| `backend/app/portability.py` | Exports and imports schedule config |
| `frontend/src/pages/JobDetail.jsx` | Schedule controls UI |

## See

- Source: [models.py](../../../backend/app/models.py)
- Scheduler: [scheduler.py](../../../backend/app/scheduler.py)
