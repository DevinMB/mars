---
type: object
title: ExternalEndpoint (Outside systems)
description: Operator-declared non-Flink producer or consumer attached to a pipeline resource key
cluster: pipelines
universe: live
status: verified
entity: backend/app/models.py
verified_at: 2026-12-12
verified_ref: 6041a53
---

# ExternalEndpoint (Outside systems)

Product UI calls this an **Outside system** on the Pipeline map; code and DB store it as `ExternalEndpoint` (`external_endpoints`).

## Why this shape

MARS can infer Flink-to-Flink data flow from job SQL and catalog entries, but cannot see external collectors writing to a Kafka topic or downstream APIs reading from one. Keying external endpoints by `resource_key` (derived from `lineage.resource_of`, e.g., topic or database identity) keeps them attached even when multiple [CatalogEntry](catalog-entry.md) definitions point at the same underlying topic.

## Shape

- `id`, `resource_key` (indexed string matching `lineage.resource_of`), `name` (128), `direction` (`"produces"` | `"consumes"`), `note` (512), `created_by`.
- Purely informational for the pipeline graph; never executed or contacted by Flink or MARS.

Citations: `backend/app/models.py:478-495`, `backend/app/routes/pipeline.py:18-71`, `backend/app/lineage.py`.

## Connected to

- **owns:** none
- **owned-by:** none (loosely attached by `resource_key`)
- **joins:** Pipeline resource nodes computed from [CatalogEntry](catalog-entry.md) + [ConnectorManifest](../execution/connector-manifest.md) `identity`
- **looks-like-but-is-not:** [CatalogEntry](catalog-entry.md) (actual Flink `CREATE TABLE` DDL)

## If you change this

- **Hits:**
  - `backend/app/lineage.py` (changes to `resource_of` key format can orphan existing `resource_key` rows)
  - `backend/app/routes/pipeline.py:33-71`
  - `frontend/src/pages/Pipeline.jsx`
  - `backend/tests/test_pipeline.py`
- **Does not hit:**
  - `backend/app/submitter.py`, `backend/app/scheduler.py` (never included in job SQL)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/routes/pipeline.py` | Returns pipeline graph; adds and removes external endpoints |
| `frontend/src/pages/Pipeline.jsx` | Renders outside nodes and add/remove controls |

## See

- Source: [models.py](../../../backend/app/models.py)
- Routes: [pipeline.py](../../../backend/app/routes/pipeline.py)
- Lineage: [lineage.py](../../../backend/app/lineage.py)
