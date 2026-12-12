---
type: object
title: JobRun
description: One Flink submission attempt, its live state, checkpoint/savepoint paths, and stop-in-flight guard
cluster: pipelines
universe: live
status: verified
entity: backend/app/models.py
verified_at: 2026-12-12
verified_ref: 6041a53
---

# JobRun

A single submission of a [Job](job.md) (`job_runs` table), linking a MARS action to Flink's 32-character `flink_job_id` and its recorded state locations.

## Why this shape

Without Flink High Availability, a JobManager restart forgets every job and its last checkpoint path. Recording `checkpoint_path` during reconciliation preserves the latest recovery point in MARS's DB. `stop_requested_at` lives in the DB (not memory) because Flink marks a job `FINISHED` slightly before confirming its savepoint; without that marker, reconciliation and the supervisor would treat a planned stop as a finished run and restart it on a discarded checkpoint.

## Shape

- Keys & links: `id`, `job_id` (FK `jobs.id` cascade), `job_version`, `flink_job_id` (indexed, null while submitting).
- Lifecycle `state` (`RunState`): `submitting` | `running` | `restarting` | `finished` | `failed` | `canceled`. Active states blocking duplicate starts: `running`, `restarting`, `submitting`.
- Recovery & timing fields: `savepoint_path`, `savepoint_removed_at` (set by retention; never offered again once set), `savepoint_bytes`, `savepoint_ms`, `stop_requested_at`, `checkpoint_path`, `checkpoint_at`, `restored_from`.
- Diagnostics & audit: `error_summary`, `error_detail`, `restarts`, `acknowledged_at`/`acknowledged_by`, `triggered_by_schedule`, `submitted_by`.

Citations: `backend/app/models.py:68-78`, `backend/app/models.py:406-459`, `backend/app/submitter.py:276-455`.

## Connected to

- **owns:** none
- **owned-by:** [Job](job.md) (`job_id`)
- **joins:** Flink REST job overview via `flink_job_id` on the owning job's [Target](../execution/target.md)
- **looks-like-but-is-not:** [BatchOperation](../execution/batch-operation.md) (tracks a multi-job maintenance sequence, not an individual Flink execution)

## If you change this

- **Hits:**
  - `backend/app/models.py:333-382` (`Job.latest_savepoint` and `Job.restore_point`)
  - `backend/app/submitter.py:305-455` (`stop_with_savepoint`, `expire_stale_submissions`, `refresh_states`)
  - `backend/app/scheduler.py:114-167` (reconcile + supervisor restart guard)
  - `backend/app/savepoints.py:47-96` (savepoint pruning skips restore point and latest run's `restored_from`)
  - `backend/app/state_estimates.py`, `backend/app/metrics.py`
  - `backend/tests/test_run_states.py`, `test_restore_point.py`, `test_stop_race.py`, `test_savepoints.py`
- **Does not hit:**
  - `backend/app/portability.py` (run history is intentionally excluded from YAML exports)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/submitter.py` | Creates runs, updates states/checkpoints/savepoints |
| `backend/app/savepoints.py` | Marks pruned savepoints with `savepoint_removed_at` |
| `backend/app/routes/jobs.py` | Exposes run history, activity feed, acknowledgement, savepoints |
| `frontend/src/pages/JobDetail.jsx`, `Activity.jsx` | Run timeline, vitals, failure acknowledgement |

## See

- Source: [models.py](../../../backend/app/models.py)
- Submitter: [submitter.py](../../../backend/app/submitter.py)
- Retention: [savepoints.py](../../../backend/app/savepoints.py)
