---
type: object
title: Target (Cluster)
description: Registered Flink cluster (REST + SQL Gateway endpoints) that jobs are placed on and moved between
cluster: execution
universe: live
status: verified
entity: backend/app/models.py
verified_at: 2026-12-12
verified_ref: 6041a53
---

# Target (Cluster)

Product UI calls this a **Cluster**; code, DB, and API store it as `Target` (`targets` table, `/api/targets`).

## Why this shape

Flink session clusters do not support pinning a job to a host inside one cluster. Expressing placement as separate `Target` clusters keeps multi-host scaling and rolling upgrades explicit while remaining compatible with single-cluster installs (`DEFAULT_TARGET = "default"`, auto-seeded from `MARS_FLINK_REST_URL` and `MARS_SQL_GATEWAY_URL`). `ui_url` exists separately because the backend talks to container-internal addresses like `http://jobmanager:8081` that browsers cannot open.

## Shape

- `Target`: unique `name` (64), `flink_rest_url`, `gateway_url`, optional `ui_url`, `labels` (JSON dict, informational), `is_default` (bool; exactly one default), `enabled` (bool).
- Runtime resolution: `TargetRegistry` caches one `JobSubmitter` per target and invalidates it whenever `(flink_rest_url, gateway_url)` changes (`targets.py:91-106`).
- `Job.target_name = None` resolves to the default target via `TargetRegistry.resolve` (`targets.py:72-89`).

Citations: `backend/app/models.py:87-120`, `backend/app/targets.py:28-131`, `backend/app/routes/targets.py:65-392`.

## Connected to

- **owns:** cached `JobSubmitter`, `FlinkClusterClient`, and `SqlGatewayClient` instances in `TargetRegistry`
- **owned-by:** none
- **joins:** [Job](../pipelines/job.md) via `Job.target_name`; [SharedStorage](shared-storage.md) checks keyed by cluster pair; [BatchOperation](batch-operation.md) via `BatchOperation.cluster`
- **looks-like-but-is-not:** `remote-target/docker-compose.yml` (the Compose template rendered by `cluster_setup.py` when adding a cluster, not a DB row)

## If you change this

- **Hits:**
  - `backend/app/targets.py` (`ensure_default`, `resolve`, `submitter`, `forget`)
  - `backend/app/scheduler.py:114-135` (reconciles per-target so a cluster never marks another cluster's jobs missing)
  - `backend/app/moves.py:60-170` (checks destination slots, Flink version compatibility, and shared storage)
  - `backend/app/shared_storage.py`, `backend/app/routes/targets.py`, `backend/app/cluster_setup.py`
  - `frontend/src/pages/Cluster.jsx`, `frontend/src/components/TargetForm.jsx`, `AddClusterGuide.jsx`
- **Does not hit:**
  - `backend/app/portability.py` imports (exported `targets` are descriptive metadata only; targets are registered separately on each install, `portability.py:84-85`)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/routes/targets.py` | CRUD, live probes, resources, setup guide, shared-storage checks |
| `backend/app/targets.py` | Resolves job targets and caches clients |
| `backend/app/scheduler.py` | Reconciles runs per target |
| `frontend/src/pages/Cluster.jsx` | Cluster management, resources, and rolling upgrade UI |

## See

- Source: [models.py](../../../backend/app/models.py)
- Registry: [targets.py](../../../backend/app/targets.py)
- Routes: [targets.py](../../../backend/app/routes/targets.py)
