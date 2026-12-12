---
type: process
title: Draft SQL with AI assistance
description: Grounded single-shot SQL drafting or amending with catalog/sample schema context and one Flink validation repair pass
universe: live
status: verified
consumes: [../objects/platform/ai-provider.md, ../objects/platform/secret.md, ../objects/pipelines/catalog-entry.md]
produces: [../objects/pipelines/job.md]
verified_at: 2026-12-12
verified_ref: 6041a53
---

# Draft SQL with AI assistance

Produces a validated Flink SQL statement draft (or amendment to existing SQL) for the job editor using the configured [AiProvider](../objects/platform/ai-provider.md), without ever submitting it.

## Input -> Movement -> Output

Input is a user prompt, the job's selected [CatalogEntry](../objects/pipelines/catalog-entry.md) tables (columns, types, and optionally sampled JSON document field names), job type, and optional `current_sql`. MARS builds a grounded prompt via `drafting.py`, calls `AiClient.complete()`, strips fences/thinking tags, validates that the draft is a single safe query/`INSERT` statement through Flink `EXPLAIN`, and feeds any translated error (`explain.py`) back to the model for at most one repair pass. Output is a `DraftResponse` text returned to the browser editor for human review.

## Why this shape

`draft_statement()` receives a `validate` callback instead of a submitter so the drafting module structurally cannot submit a job (`drafting.py:14-17,152-166`). Restricting drafts to one `INSERT`/`SELECT`/`WITH`/`VALUES`/`EXECUTE STATEMENT SET` statement prevents unreviewed model output from executing arbitrary setup DDL during validation (`drafting.py:169-178`).

## Steps

1. Route `POST /api/jobs/draft` loads the singleton `AiProvider`, decrypts its referenced [Secret](../objects/platform/secret.md) via `routes/ai.py:config_for`, and gathers catalog table schemas (`backend/app/routes/jobs.py:557-633`, `backend/app/routes/ai.py:29-80`).
2. `draft_statement()` chooses `SYSTEM` or `AMEND_SYSTEM` and builds a grounded prompt separating `SOURCES`, `SINKS`, and `TABLES` (`backend/app/drafting.py:83-150,180-187`).
3. Calls `AiClient.complete()` and cleans `<think>` blocks / markdown fences with `_clean()` (`backend/app/drafting.py:61-80,189-196`, `backend/app/ai.py:181-238`).
4. Runs `validate_draft()` (single-statement allowlist + Flink `EXPLAIN` validation + `explain.explain()` error translation); if compilation fails and `repair=True`, sends one repair prompt with the error and hint and re-validates (`backend/app/drafting.py:169-235`, `backend/app/explain.py:117-288`).

## If you change this

- **Hits:**
  - `backend/app/drafting.py`, `backend/app/ai.py`, `backend/app/explain.py`
  - `backend/app/routes/jobs.py:557-633`, `backend/app/routes/ai.py`
  - `frontend/src/components/PromptPanel.jsx`, `frontend/src/pages/JobEditor.jsx`
  - `backend/tests/test_ai_settings_security.py`, `test_validation_safety.py`
- **Does not hit:**
  - `backend/app/scheduler.py`, `backend/app/moves.py`, `backend/app/batches.py` (drafting never mutates runs or clusters)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/drafting.py` | Prompt assembly, output cleaning, validate-and-repair loop |
| `backend/app/ai.py` | Provider HTTP client (Ollama, Anthropic, OpenAI-compatible) |
| `backend/app/routes/jobs.py` | Wires catalog context and Flink validator into `draft_statement` |

## See

- Objects: [AiProvider](../objects/platform/ai-provider.md), [CatalogEntry](../objects/pipelines/catalog-entry.md), [Secret](../objects/platform/secret.md)
- Source: [drafting.py](../../backend/app/drafting.py)
- Client: [ai.py](../../backend/app/ai.py)
