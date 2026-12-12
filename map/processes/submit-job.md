---
type: process
title: Submit and validate a job
description: Assemble catalog DDL + job SQL, resolve secrets at the last moment, replay on SQL Gateway, and record JobRun
universe: live
status: verified
consumes: [../objects/pipelines/job.md, ../objects/pipelines/catalog-entry.md, ../objects/execution/target.md, ../objects/platform/secret.md]
produces: [../objects/pipelines/job-run.md]
verified_at: 2026-12-12
verified_ref: 6041a53
---

# Submit and validate a job

Turns a stored [Job](../objects/pipelines/job.md) and its referenced [CatalogEntry](../objects/pipelines/catalog-entry.md) definitions into either an `EXPLAIN` plan (validate) or a running Flink job recorded as a [JobRun](../objects/pipelines/job-run.md).

## Input -> Movement -> Output

Input is a `Job` row, its ordered `catalog_refs`, optional `savepoint_path`, and the resolved [Target](../objects/execution/target.md). MARS collects DDL in order, injects automatic Kafka consumer groups when omitted, commits a `SUBMITTING` run before any network call, checks the cluster for a running duplicate, resolves `${secret:name}` only in memory, and executes the script over an ephemeral SQL Gateway session. Output is a `JobRun` with `flink_job_id` (or a failed run with redacted `error_summary`) and Prometheus submission counter increment.

## Why this shape

Committing the `SUBMITTING` `JobRun` before awaiting Flink prevents holding SQLite's single writer lock across slow network calls (which would freeze the event loop and scheduler) and blocks duplicate clicks. Checking the live cluster (`_running_copy`) prevents duplicate output if the DB state went stale. Resolving `${secret:name}` last guarantees plaintext credentials never touch stored SQL, version history, or logs.

## Steps

1. Resolve target submitter via `TargetRegistry.for_job_submitter` (`backend/app/targets.py:111-112`).
2. Assemble statements without secrets via `JobSubmitter.build_script`, injecting `properties.group.id` for Kafka sources with automatic consumer groups (`backend/app/submitter.py:87-121`).
3. For **validate**: preflight every statement with `_validation_action` (blocking CTAS and unsafe DDL), resolve secrets, run `setup` DDL and `EXPLAIN` queries, redact any error, and record plan lineage via `lineage.record_plan` (`backend/app/submitter.py:41-59,123-145`, `backend/app/lineage.py:103-115`).
4. For **submit**: insert and commit `JobRun(state="submitting")` before any `await` (`backend/app/submitter.py:164-189`).
5. Query Flink for an already-running `mars:<job.name>` copy via `_running_copy`; fail early if found (`backend/app/submitter.py:215-226,276-292`).
6. Resolve `${secret:name}` via `SecretStore.resolve`, open a SQL Gateway session with `pipeline.name = mars:<job.name>`, apply `execution.savepoint.path` if restoring, replay DDL, submit the statement, and record `flink_job_id` + `RUNNING` (`backend/app/submitter.py:228-274`).

## If you change this

- **Hits:**
  - `backend/app/submitter.py`, `backend/app/gateway.py`, `backend/app/lineage.py`
  - `backend/app/routes/jobs.py` (`validate_job`, `validate_draft`, `run_job`)
  - `backend/app/scheduler.py` and `backend/app/moves.py` (both call `submit`)
  - `backend/tests/test_submit_locking.py`, `test_validation_safety.py`, `test_secrets.py`
- **Does not hit:**
  - `backend/app/drafting.py` (drafting calls validate only; never calls `submit`)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/submitter.py` | Owns `build_script`, `validate`, `submit`, `_submit`, `_start` |
| `backend/app/routes/jobs.py` | HTTP endpoints for `/validate`, `/{name}/validate`, `/{name}/run` |
| `backend/app/scheduler.py` | Calls `submit` for cron and supervisor schedules |

## See

- Objects: [Job](../objects/pipelines/job.md), [CatalogEntry](../objects/pipelines/catalog-entry.md), [JobRun](../objects/pipelines/job-run.md), [Secret](../objects/platform/secret.md)
- Source: [submitter.py](../../backend/app/submitter.py)
