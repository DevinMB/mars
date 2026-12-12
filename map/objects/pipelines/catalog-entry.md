---
type: object
title: CatalogEntry (Sources & Sinks)
description: Reusable CREATE TABLE definition (+ CatalogVersion history) replayed ahead of job SQL
cluster: pipelines
universe: live
status: verified
entity: backend/app/models.py
verified_at: 2026-12-12
verified_ref: 6041a53
---

# CatalogEntry (Sources & Sinks)

Product UI calls this a **Catalog table** (or **Source / Sink**); code and DB store it as `CatalogEntry` (`catalog_entries`) with immutable snapshots in `CatalogVersion` (`catalog_versions`).

## Why this shape

Flink SQL Gateway sessions are ephemeral and MARS requires no external metastore. Storing each `CREATE TABLE` once and replaying it before a job's statement gives jobs reusable, versioned table definitions without embedding connection passwords (kept as `${secret:name}`). `CatalogVersion` exists because one entry feeds many jobs, so editing a column or Kafka consumer group silently affects downstream jobs.

## Shape

- `CatalogEntry`: unique `name` (128), `kind` (`source` | `sink` | `table`), `connector`, `sql_text`, `options_json` (reopens connector form), `version` (monotonic int), `versions` cascade delete-orphan.
- `CatalogVersion`: `(entry_id, version)` unique constraint, stores `sql_text`, `description`, `options_json`, `note`, `created_by`.
- Effective read/write role in the pipeline map is derived per job from Flink's `EXPLAIN` plan or SQL text (`lineage.job_usage`), not trusted from `CatalogEntry.kind`.

Citations: `backend/app/models.py:239-294`, `backend/app/lineage.py:1-19`, `backend/app/routes/catalog.py:121-265`.

## Connected to

- **owns:** `CatalogVersion` (`catalog_versions`)
- **owned-by:** none (top-level definition)
- **joins:** [Job](job.md) via `Job.catalog_refs` JSON name list; [ConnectorManifest](../execution/connector-manifest.md) via `connector` identifier; [Secret](../platform/secret.md) via `${secret:name}` placeholders in `sql_text`
- **looks-like-but-is-not:** [ExternalEndpoint](external-endpoint.md) (non-Flink producers/consumers attached to a resource key, not SQL DDL)

## If you change this

- **Hits:**
  - `backend/alembic/` (new migration required; CI runs `alembic check`)
  - `backend/app/submitter.py:87-120` (`build_script` replays `sql_text` and injects automatic `properties.group.id` on Kafka sources)
  - `backend/app/lineage.py:57-115`, `backend/app/guards.py` (table usage, consumer groups, pre-flight checks)
  - `backend/app/portability.py:159-266` (YAML export/import schema)
  - `backend/app/routes/catalog.py`, `frontend/src/pages/Catalog.jsx`, `frontend/src/pages/CatalogEditor.jsx`
- **Does not hit:**
  - Running Flink jobs already executing on a cluster (DDL is only replayed on next validation/submission)
  - [Secret](../platform/secret.md) ciphertext (references stay placeholders until submission)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/routes/catalog.py` | CRUD, version history, health check, source sampling |
| `backend/app/submitter.py` | Reads `sql_text` to assemble submission scripts |
| `backend/app/portability.py` | Exports and imports definitions as YAML |
| `frontend/src/pages/Catalog.jsx`, `CatalogEditor.jsx` | Authoring UI and connector form |

## See

- Source: [models.py](../../../backend/app/models.py)
- Routes: [catalog.py](../../../backend/app/routes/catalog.py)
- Lineage: [lineage.py](../../../backend/app/lineage.py)
