---
type: object
title: SchemaRegistry
description: Singleton optional Confluent Schema Registry config for inspecting subjects and deriving Flink SQL columns from Avro
cluster: platform
universe: live
status: verified
entity: backend/app/models.py
verified_at: 2026-12-12
verified_ref: 6041a53
---

# SchemaRegistry

Product UI configures this under **Settings -> Schema Registry**; code and DB store a single optional row in `SchemaRegistry` (`schema_registry` table) consumed by `RegistryClient` (`backend/app/schemaregistry.py`).

## Why this shape

Many Flink installations never use Avro or a Schema Registry, so the integration is a single optional row (`enabled = False` by default) whose credential lives in [Secret](secret.md) via `secret_name`. When enabled, it lets operators browse subjects and auto-populate Flink SQL columns from Avro record schemas without manually transcribing types.

## Shape

- Singleton row: `url`, `auth_method` (`none` | `basic` | `bearer`), `username`, `secret_name` (reference into `secrets`), `enabled`, `timeout_seconds` (10), `updated_by`.
- `columns_from_schema()` translates Avro record fields to Flink SQL types (`avro_to_sql`) and returns `(columns, warnings)`; non-record schemas raise `RegistryError` (`schemaregistry.py:115-200`).

Citations: `backend/app/models.py:165-185`, `backend/app/schemaregistry.py:37-271`, `backend/app/routes/schemaregistry.py:33-174`.

## Connected to

- **owns:** none
- **owned-by:** singleton row in `schema_registry`
- **joins:** [Secret](secret.md) via `secret_name`; feeds column definitions into [CatalogEntry](../pipelines/catalog-entry.md) authoring
- **looks-like-but-is-not:** `ConnectorRegistry` in `backend/app/registry.py` (which loads connector manifests, not Avro schemas)

## If you change this

- **Hits:**
  - `backend/app/schemaregistry.py` (`RegistryClient`, `avro_to_sql`, `columns_from_schema`)
  - `backend/app/routes/schemaregistry.py`
  - `frontend/src/components/RegistryPanel.jsx`, `frontend/src/components/SchemaFill.jsx`
- **Does not hit:**
  - `backend/app/submitter.py` (Flink itself talks to the Schema Registry at runtime based on the table's `WITH` options)
  - `backend/app/portability.py` (instance registry settings are not exported)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/routes/schemaregistry.py` | Admin config/test, subject listing, and schema-to-columns fetch |
| `backend/app/schemaregistry.py` | HTTP client and Avro-to-Flink type converter |
| `frontend/src/components/RegistryPanel.jsx`, `SchemaFill.jsx` | Settings and catalog column auto-fill UI |

## See

- Source: [models.py](../../../backend/app/models.py)
- Client: [schemaregistry.py](../../../backend/app/schemaregistry.py)
- Routes: [schemaregistry.py](../../../backend/app/routes/schemaregistry.py)
