---
type: object
title: SharedStorage (Job moves check)
description: Bidirectional Flink read/write proof and cached state verifying two clusters share savepoint storage
cluster: execution
universe: live
status: verified
entity: backend/app/shared_storage.py
verified_at: 2026-12-12
verified_ref: 6041a53
---

# SharedStorage (Job moves check)

Product UI displays this as **Job moves** (`Not set up` / `Ready` / `Not working`) on each non-default cluster card; code implements it in `backend/app/shared_storage.py` (`StorageCheck`, `JobMoves`).

## Why this shape

Two separate clusters on different hosts can both report `file:///flink-state/savepoints` while pointing at different local disks. Instead of trusting config strings or storing an unchecked toggle, MARS proves sharing by running a tiny Flink batch job on each cluster to write a random token into `<savepoint-dir>/mars-storage-check` and having the other cluster read it back in both directions.

## Shape

- Checks Flink config keys `execution.checkpointing.savepoint-dir` or `state.savepoints.dir` (`shared_storage.py:30,50-65`).
- Probe folder name `PROBE_DIR = "mars-storage-check"` (deliberately not dot/underscore-prefixed because Flink's filesystem source skips hidden paths, `shared_storage.py:31-33`).
- Persisted check results live in a JSON file under `MARS_DATA_DIR` (`shared_storage.recorded` / `_record`), keeping `last_shared_at` and `shared_dir` across later failures so `"not_working"` is distinguished from `"not_set_up"`.
- `job_moves()` computes live readiness from the recorded check AND the clusters' currently reported savepoint directories (`shared_storage.py:209-236`).

Citations: `backend/app/shared_storage.py:1-247`, `backend/app/moves.py:60-84`, `backend/app/routes/targets.py:118-223`.

## Connected to

- **owns:** `StorageCheck`, `JobMoves`
- **owned-by:** `MARS_DATA_DIR` state file (not a SQLAlchemy table)
- **joins:** [Target](target.md) pairs (`default` + peer cluster); gates [Job](../pipelines/job.md) moves in `moves.py`
- **looks-like-but-is-not:** Savepoints in [JobRun](../pipelines/job-run.md) (actual job state; retention explicitly ignores `mars-storage-check`)

## If you change this

- **Hits:**
  - `backend/app/moves.py:60-84` (`_shared_dir` gates every stateful move)
  - `backend/app/routes/targets.py:118-223` (storage status, check trigger, turn-off, NFS setup guide)
  - `backend/app/nfs.py`, `frontend/src/components/JobMoves.jsx`
  - `backend/tests/test_shared_storage.py`, `backend/tests/test_moves.py`
- **Does not hit:**
  - `backend/alembic/` (not stored in SQLite/Postgres)
  - Running jobs on a single cluster (only required when moving jobs across clusters)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/shared_storage.py` | Runs bidirectional Flink probe and computes readiness state |
| `backend/app/routes/targets.py` | Exposes status, check, setup, and turn-off endpoints |
| `frontend/src/components/JobMoves.jsx` | Guided setup and verification UI |

## See

- Source: [shared_storage.py](../../../backend/app/shared_storage.py)
- Moves: [moves.py](../../../backend/app/moves.py)
- Docs: [deployment.md](../../../docs/deployment.md)
