---
type: object
title: ConnectorManifest
description: JSON contract defining connector options, secret fields, columns, and resource identity for DDL forms
cluster: execution
universe: live
status: verified
entity: backend/app/registry.py
verified_at: 2026-12-12
verified_ref: 6041a53
---

# ConnectorManifest

A JSON descriptor (`Connector` in `backend/app/registry.py`) loaded either from bundled files in `backend/manifests/*.json` or discovered from `mars-manifest.json` inside connector JARs on `MARS_CONNECTOR_LIB_DIR`.

## Why this shape

Flink's built-in connectors (Kafka, datagen, filesystem, print) ship no UI metadata, so MARS bundles them; third-party/custom connectors drop a `mars-manifest.json` inside their JAR so new connectors appear in the console without modifying console code. Discovered JAR manifests override bundled manifests with the same `connector` identifier.

## Shape

- Bundled manifests: `backend/manifests/{datagen,filesystem,kafka,print}.json`.
- JAR discovery: scans `MARS_CONNECTOR_LIB_DIR` (`/jars` in Docker Compose, mounted read-only from `./flink/jars`) for `MANIFEST_ENTRY = "mars-manifest.json"` (`SUPPORTED_MANIFEST_VERSION = 1`).
- Key fields: `connector`, `displayName`, `kinds`, `supportsHealthCheck`, `options` (`ConnectorOption` with `required`, `secret`, `visibleWhen`, `satisfiedBy`), `columns`, `identity` (`server`, `name`, `label` used by `lineage.resource_of` to group catalog tables on the same topic/DB).

Citations: `backend/app/registry.py:1-230`, `backend/app/deps.py:21-33`, `docker-compose.yml:99-101`.

## Connected to

- **owns:** `ConnectorOption`, `ConnectorColumn`
- **owned-by:** `ConnectorRegistry` singleton (`deps.get_registry`)
- **joins:** [CatalogEntry](../pipelines/catalog-entry.md) via `CatalogEntry.connector`; `ddl.build_create_table` via option metadata; `lineage.resource_of` via `identity`
- **looks-like-but-is-not:** `flink/connectors.image` (the OCI image ref whose JARs are copied into the released Flink image by `.github/workflows/release.yml`)

## If you change this

- **Hits:**
  - `backend/app/registry.py` (schema parsing / `SUPPORTED_MANIFEST_VERSION`)
  - `backend/app/ddl.py` (renders `CREATE TABLE` DDL from form options)
  - `backend/app/lineage.py` (uses `identity` to compute resource keys for pipeline grouping)
  - `backend/app/routes/system.py` (serves `/api/connectors` to the UI)
  - `frontend/src/components/ConnectorPicker.jsx`, `ConnectorForm.jsx`
  - `backend/tests/test_registry.py`, `test_ddl.py`
  - **External consumer:** companion connector repository that embeds `mars-manifest.json` inside its JARs (must stay compatible with `manifestVersion: 1`)
- **Does not hit:**
  - Existing stored `CatalogEntry.sql_text` rows (already rendered DDL; only affects form reopening/new entries)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/registry.py` | Loads bundled and JAR manifests at startup |
| `backend/app/routes/system.py` | Exposes connector catalogue to frontend |
| `frontend/src/components/ConnectorForm.jsx` | Renders dynamic form fields and secret pickers |

## See

- Source: [registry.py](../../../backend/app/registry.py)
- Bundled manifests: [kafka.json](../../../backend/manifests/kafka.json)
- Docs: [connectors.md](../../../docs/connectors.md)
