---
type: object
title: Job (+ JobVersion)
description: Stored Flink SQL job definition, catalog refs, placement target, tags, and restore-point logic
cluster: pipelines
universe: live
status: verified
entity: backend/app/models.py
verified_at: 2026-12-12
verified_ref: 6041a53
---

# Job (+ JobVersion)

Product UI calls this a **Job**; code and DB store `Job` (`jobs`) and its saved SQL history in `JobVersion` (`job_versions`).

## Why this shape

`Job` separates the durable pipeline definition from execution history ([JobRun](job-run.md)). `target_name = None` intentionally resolves to the default [Target](../execution/target.md) so single-cluster upgrades need no per-job migration. `tables_read`/`tables_written` cache Flink's `EXPLAIN` plan keyed by a SHA-256 fingerprint of `(sql_text, catalog_refs)` so the pipeline map stays accurate when Flink is reachable and falls back to SQL parsing when it changes.

## Shape

- `Job`: unique `name` (128), `job_type` (`streaming` | `batch`), `sql_text`, `catalog_refs` (JSON list of [CatalogEntry](catalog-entry.md) names, order-significant), `target_name` (nullable -> default cluster), `tags` (JSON list, unversioned), `version` (int), `enabled`.
- Cached plan lineage: `tables_read`, `tables_written`, `tables_from` (`"plan"`), `tables_key` (`lineage.fingerprint`).
- Computed properties on `Job`:
  - `latest_savepoint`: newest unremoved `JobRun.savepoint_path` (`models.py:333-344`).
  - `restore_point`: newest of unremoved savepoints and non-failed checkpoints, skipping checkpoints that a later run restored from and then failed without completing a new checkpoint (`models.py:347-382`).
- `JobVersion`: `(job_id, version)` unique constraint, stores `sql_text`, `catalog_refs`, `note`, `created_by`.

Citations: `backend/app/models.py:296-404`, `backend/app/lineage.py:65-115`, `backend/app/routes/jobs.py:167-395`.

## Connected to

- **owns:** [JobRun](job-run.md) (`runs`, ordered newest-first), `JobVersion` (`versions`), [Schedule](schedule.md) (`schedule`, 1:1)
- **owned-by:** none
- **joins:** [CatalogEntry](catalog-entry.md) via `catalog_refs` names; [Target](../execution/target.md) via `target_name` (or default when null)
- **looks-like-but-is-not:** [JobRun](job-run.md) (one Flink submission instance, not the definition)

## If you change this

- **Hits:**
  - `backend/alembic/` (migration + `alembic check`)
  - `backend/app/models.py:333-382` (`latest_savepoint` / `restore_point` are shared by routes, scheduler, moves, and retention)
  - `backend/app/routes/jobs.py`, `backend/app/schemas.py`
  - `backend/app/submitter.py`, `backend/app/moves.py`, `backend/app/batches.py`, `backend/app/portability.py`
  - `frontend/src/pages/Jobs.jsx`, `JobDetail.jsx`, `JobEditor.jsx`
- **Does not hit:**
  - `tags` edits do not bump `Job.version` or write a `JobVersion` (`models.py:321-323`)
  - Changing `target_name` is refused while a job is active (`docs/deployment.md`, `routes/jobs.py`)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/routes/jobs.py` | CRUD, validation, drafting, preview, run/stop/move, tags, schedule |
| `backend/app/scheduler.py` | Reads `enabled`, `schedule`, `restore_point` |
| `backend/app/portability.py` | Exports and imports job definitions and schedules |
| `frontend/src/pages/Jobs.jsx`, `JobDetail.jsx`, `JobEditor.jsx` | List, operations, and SQL authoring UI |

## See

- Source: [models.py](../../../backend/app/models.py)
- Routes: [jobs.py](../../../backend/app/routes/jobs.py)
- Submitter: [submitter.py](../../../backend/app/submitter.py)
