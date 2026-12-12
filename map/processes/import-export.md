---
type: process
title: Export and import definitions
description: Safe YAML definition export/import with dry-run, alias/depth guards, and strict exclusion of secrets, users, and run history
universe: live
status: verified
consumes: [../objects/pipelines/catalog-entry.md, ../objects/pipelines/job.md, ../objects/pipelines/schedule.md, ../objects/execution/target.md, ../objects/platform/secret.md]
produces: [../objects/pipelines/catalog-entry.md, ../objects/pipelines/job.md, ../objects/pipelines/schedule.md]
verified_at: 2026-12-12
verified_ref: 6041a53
---

# Export and import definitions

Serializes MARS pipeline definitions to a reviewable YAML document (`format: 1`) and imports them back with dry-run support and strict input validation.

## Input -> Movement -> Output

Export reads [CatalogEntry](../objects/pipelines/catalog-entry.md), [Job](../objects/pipelines/job.md), [Schedule](../objects/pipelines/schedule.md), descriptive [Target](../objects/execution/target.md) metadata, and referenced [Secret](../objects/platform/secret.md) names (never values). Import enforces a 5 MiB size limit, parses YAML via `_ImportLoader` (rejecting YAML aliases and nesting >= 40), validates all fields and cron/timezone values, and applies or dry-runs changes to catalog entries, jobs, and schedules. Output is YAML text on export, or an `ImportOutcome` summary on import.

## Why this shape

Exports are meant to be committed to Git or shared in PRs, so secret values, users, password hashes, and operational run history are deliberately excluded — only `${secret:name}` placeholders and a `secrets_required` checklist appear (`portability.py:12-20`). `_ImportLoader` blocks YAML alias bombs and deep recursion before validation runs (`portability.py:46-60`).

## Steps

1. Export via `GET /api/export` -> `portability.export_all` -> `to_yaml`, collecting catalog entries, jobs (with tags and schedule), descriptive targets, and `referenced_secrets` (`backend/app/routes/portability.py:18-30`, `backend/app/portability.py:149-251`).
2. Import via `POST /api/import` enforces `MAX_IMPORT_BYTES` (5 MiB) and parses via `portability.parse` using `_ImportLoader` (`backend/app/routes/portability.py:33-58`, `backend/app/portability.py:43-60,253-264`).
3. `_validate_payload` verifies `format == 1`, unique names (1–128 chars), allowed kinds/types, clean tags, and valid `ZoneInfo` + `croniter` expressions (`backend/app/portability.py:62-123`).
4. `import_all` creates or updates catalog entries, jobs, and schedules (with `dry_run` preview mode), leaving targets untouched and reporting any missing `secrets_required` (`backend/app/portability.py:266-424`).
5. First-install example seeding (`seeding.seed_examples`) reuses `import_all` against `examples/getting-started.yaml` (`backend/app/seeding.py`, `backend/app/main.py:73-74`).

## If you change this

- **Hits:**
  - `backend/app/portability.py`, `backend/app/routes/portability.py`, `backend/app/seeding.py`
  - `examples/getting-started.yaml` (must stay valid under `FORMAT_VERSION = 1`)
  - `frontend/src/components/BackupPanel.jsx`
  - `backend/tests/test_import_safety.py`
- **Does not hit:**
  - `backend/app/restore_drill.py` (tests full SQLite volume + `secret.key` + Flink state backups, not YAML exports)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/portability.py` | YAML schema validation, export, and dry-run/apply import |
| `backend/app/routes/portability.py` | HTTP `/api/export` and `/api/import` endpoints |
| `backend/app/seeding.py` | Seeds starter examples on fresh installs |

## See

- Objects: [CatalogEntry](../objects/pipelines/catalog-entry.md), [Job](../objects/pipelines/job.md), [Schedule](../objects/pipelines/schedule.md), [Secret](../objects/platform/secret.md)
- Source: [portability.py](../../backend/app/portability.py)
- Examples: [getting-started.yaml](../../examples/getting-started.yaml)
