---
type: object
title: Secret
description: Fernet-encrypted credential referenced by ${secret:name} and decrypted only at submission or outbound call time
cluster: platform
universe: live
status: verified
entity: backend/app/models.py
verified_at: 2026-12-12
verified_ref: 6041a53
---

# Secret

Product UI manages these under **Settings -> Secrets**; code and DB store encrypted rows in `Secret` (`secrets` table) managed by `SecretStore` (`backend/app/secrets.py`).

## Why this shape

Job SQL, catalog DDL, diffs, version history, and YAML exports are shown in the UI and shared in version control. Storing credentials in `secrets` and referencing `${secret:name}` keeps plaintext out of SQL, versions, and exports — decryption happens only at the final step before sending DDL to the Flink SQL Gateway or making an authenticated provider call. One secret store serves connectors, [AiProvider](ai-provider.md), [SchemaRegistry](schema-registry.md), and `MARS_UPDATE_TOKEN_SECRET`.

## Shape

- `Secret`: unique `name` (128, restricted to `[A-Za-z0-9_.-]{1,128}` to prevent quote smuggling), `description`, `ciphertext` (Fernet token), `created_by`.
- Encryption key: generated `0600` at `<MARS_DATA_DIR>/secret.key` on first start (`secrets.py:58-88`). Losing `secret.key` makes stored secrets unrecoverable.
- `SecretStore.resolve()` substitutes `${secret:name}` placeholders; `SecretStore.redact()` performs best-effort scrubbing of known secret values from diagnostic text.

Citations: `backend/app/models.py:222-237`, `backend/app/secrets.py:35-202`, `backend/app/routes/secrets.py:18-91`.

## Connected to

- **owns:** none
- **owned-by:** `SecretStore` singleton (`deps.get_secret_store`), backed by `<MARS_DATA_DIR>/secret.key`
- **joins:** [CatalogEntry](../pipelines/catalog-entry.md) / [Job](../pipelines/job.md) via `${secret:name}`; [AiProvider](ai-provider.md) and [SchemaRegistry](schema-registry.md) via `secret_name`; [User](user.md) session signing derives from `secret.key`
- **looks-like-but-is-not:** `ApiToken` in [User](user.md) (hashed one-way for inbound MARS API auth, not reversibly encrypted)

## If you change this

- **Hits:**
  - `backend/app/secrets.py` (`SECRET_REF`, `resolve`, `redact`, `load_or_create_key`)
  - `backend/app/submitter.py` (resolves secrets right before SQL Gateway execution; never logs or persists resolved script)
  - `backend/app/routes/secrets.py`, `routes/ai.py`, `routes/schemaregistry.py`, `app/updates.py`, `app/restore_drill.py`
  - `backend/app/portability.py:12-18,149-158` (exports `secrets_required` names, never values)
  - `backend/tests/test_secrets.py`, `test_ai_settings_security.py`
- **Does not hit:**
  - Any stored `Job.sql_text` or `CatalogEntry.sql_text` (placeholders stay intact when rotating a secret value)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/secrets.py` | Encrypts, decrypts, resolves `${secret:...}`, redacts diagnostics |
| `backend/app/routes/secrets.py` | Lists names, creates/rotates, deletes secrets (never returns plaintext) |
| `frontend/src/pages/Secrets.jsx` | Secret creation and rotation UI |

## See

- Source: [models.py](../../../backend/app/models.py)
- Store: [secrets.py](../../../backend/app/secrets.py)
- Routes: [secrets.py](../../../backend/app/routes/secrets.py)
