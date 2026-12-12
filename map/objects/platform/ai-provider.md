---
type: object
title: AiProvider (AI assistant)
description: Singleton optional LLM provider configuration used by SQL drafting, with credentials stored via Secret
cluster: platform
universe: live
status: verified
entity: backend/app/models.py
verified_at: 2026-12-12
verified_ref: 6041a53
---

# AiProvider (AI assistant)

Product UI configures this under **Settings -> AI**; code and DB store a single row in `AiProvider` (`ai_provider` table) consumed through `AiClient` (`backend/app/ai.py`).

## Why this shape

One provider row serves every AI feature so switching between local Ollama, Anthropic, and OpenAI-compatible endpoints happens in one place. AI is off by default (`enabled = False`), credentials live in [Secret](secret.md) via `secret_name` rather than in this table, and authentication style (`none` | `bearer` | `header` | `basic`) is configurable rather than hardcoded per provider so custom gateways work.

## Shape

- Singleton row: `kind` (`ollama` | `anthropic` | `openai-compatible`), `base_url`, `model`, `secret_name` (reference into `secrets`), `enabled`, `timeout_seconds` (120), `auth_method`, `auth_header`, `auth_username`, `extra_headers` (JSON dict), `temperature`, `max_tokens` (1500), `updated_by`.
- `AiClient.complete()` and `AiClient.status()` raise user-facing `AiError` messages rather than returning empty completions (`ai.py:105-238`).
- Only consumer today: `drafting.draft_statement()` via `POST /api/jobs/draft` (`routes/jobs.py:557-633`).

Citations: `backend/app/models.py:122-163`, `backend/app/ai.py:29-238`, `backend/app/routes/ai.py:29-180`.

## Connected to

- **owns:** none
- **owned-by:** singleton row in `ai_provider`
- **joins:** [Secret](secret.md) via `secret_name`; consumed by [draft-sql](../../processes/draft-sql.md)
- **looks-like-but-is-not:** `backend/app/explain.py` (deterministic regex translation of Flink SQL errors, does not call an LLM)

## If you change this

- **Hits:**
  - `backend/app/ai.py` (`AiConfig`, `AiClient`, provider endpoints and auth header precedence)
  - `backend/app/routes/ai.py` (`config_for`, `set_provider`, `test_provider`)
  - `backend/app/routes/jobs.py:63-64,557-633` (imports `_row` and `config_for` from `routes/ai.py`)
  - `frontend/src/pages/Ai.jsx`, `frontend/src/components/PromptPanel.jsx`
  - `backend/tests/test_ai_settings_security.py`
- **Does not hit:**
  - `backend/app/submitter.py`, `backend/app/scheduler.py` (drafting never submits jobs)
  - `backend/app/portability.py` (instance AI config is not exported with pipeline definitions)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/routes/ai.py` | Admin read, update, and reachability test |
| `backend/app/ai.py` | Outbound HTTP client for Ollama, Anthropic, and OpenAI-compatible APIs |
| `frontend/src/pages/Ai.jsx` | Admin provider settings UI |

## See

- Source: [models.py](../../../backend/app/models.py)
- Client: [ai.py](../../../backend/app/ai.py)
- Routes: [ai.py](../../../backend/app/routes/ai.py)
