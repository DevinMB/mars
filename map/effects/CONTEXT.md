# Change-impact index

Before changing a part of MARS, open only the cards listed for that change. Do not copy waterfalls here; if a card disagrees with source code, update the card.

## Inside the repository

| If you are changing | Open these cards first | Also verify |
|---|---|---|
| SQLAlchemy models (`backend/app/models.py`) | Matching card under [../objects/CONTEXT.md](../objects/CONTEXT.md) | New migration in `backend/alembic/versions/`, `alembic heads` == 1, `alembic check` |
| Job submission, validation, or SQL replay | [submit-job](../processes/submit-job.md), [job](../objects/pipelines/job.md), [catalog-entry](../objects/pipelines/catalog-entry.md) | `test_submit_locking.py`, `test_validation_safety.py`, `test_secrets.py` |
| Savepoints, checkpoints, restore points, or stop-with-savepoint | [job-run](../objects/pipelines/job-run.md), [job](../objects/pipelines/job.md), [reconcile-and-supervise](../processes/reconcile-and-supervise.md) | `test_restore_point.py`, `test_stop_race.py`, `test_savepoints.py`, `test_run_states.py` |
| Scheduler, cron, or supervisor restarts | [reconcile-and-supervise](../processes/reconcile-and-supervise.md), [schedule](../objects/pipelines/schedule.md), [job-run](../objects/pipelines/job-run.md) | `test_stop_race.py`, `test_run_states.py` |
| Cluster placement, moves, shared storage, or bulk actions | [move-and-batch](../processes/move-and-batch.md), [target](../objects/execution/target.md), [shared-storage](../objects/execution/shared-storage.md), [batch-operation](../objects/execution/batch-operation.md) | `test_moves.py`, `test_batches.py`, `test_shared_storage.py`, `test_targets.py`, `test_state_estimates.py` |
| Pipeline map, table lineage, or external endpoints | [catalog-entry](../objects/pipelines/catalog-entry.md), [job](../objects/pipelines/job.md), [external-endpoint](../objects/pipelines/external-endpoint.md) | `test_lineage.py`, `test_pipeline.py` |
| Connector manifests or DDL form builder | [connector-manifest](../objects/execution/connector-manifest.md), [catalog-entry](../objects/pipelines/catalog-entry.md) | `test_registry.py`, `test_ddl.py`, `test_guards.py` |
| Auth, roles, cookies, PATs, or browser security middleware | [auth-and-secrets](../processes/auth-and-secrets.md), [user](../objects/platform/user.md) | `test_auth.py`, `test_auth_http.py`, `test_security_http.py`, `test_users_api.py`, `test_admin_cli.py` |
| Secret storage, `${secret:name}` syntax, or redaction | [auth-and-secrets](../processes/auth-and-secrets.md), [secret](../objects/platform/secret.md), [submit-job](../processes/submit-job.md) | `test_secrets.py`, `test_ai_settings_security.py` |
| AI provider settings or SQL drafting | [draft-sql](../processes/draft-sql.md), [ai-provider](../objects/platform/ai-provider.md) | `test_ai_settings_security.py`, `test_validation_safety.py` |
| Confluent Schema Registry or Avro column mapping | [schema-registry](../objects/platform/schema-registry.md), [catalog-entry](../objects/pipelines/catalog-entry.md) | `backend/app/schemaregistry.py` |
| YAML export/import or example seeding | [import-export](../processes/import-export.md), [catalog-entry](../objects/pipelines/catalog-entry.md), [job](../objects/pipelines/job.md) | `test_import_safety.py`, `examples/getting-started.yaml` |
| Container images, CI, Dependabot, or update checks | [../AGENTS.md](../AGENTS.md), [../../docs/development.md](../../docs/development.md) | Keep `backend/Dockerfile`, `.github/workflows/ci.yml`, `release.yml`, and `security.yml` aligned with automated update flows; run `test_updates.py` |

## External consumers pointing into MARS (backwards walk)

Nothing inside the repo imports these consumers, so changes to the contracts below break silently unless checked:

| External consumer | Contract it relies on | Cards to check |
|---|---|---|
| Companion connector repository (`flink/connectors.image`) | `mars-manifest.json` (`SUPPORTED_MANIFEST_VERSION = 1`) embedded inside connector JARs copied into `flink/jars/` | [connector-manifest](../objects/execution/connector-manifest.md) |
| Operator deployment / update workflow (e.g. `deploy.sh`, host `.env`, `docker-compose.override.yml`) | GHCR images (`ghcr.io/devinmb/mars-console`, `mars-flink`), `/healthz`, `/readyz`, `/metrics`, `MARS_*` env vars in `docker-compose.yml`, and Settings -> Version & updates | [target](../objects/execution/target.md), [../../docs/deployment.md](../../docs/deployment.md) |
| Prometheus scraper | Unauthenticated `/metrics` endpoint and container labels `prometheus.scrape` / `prometheus.port` | [../../backend/app/metrics.py](../../backend/app/metrics.py) |
| API automation using `mars_pat_*` bearer tokens | `Authorization: Bearer` header behavior (no `X-MARS-Request` required for bearer calls) and `/api/*` response schemas | [user](../objects/platform/user.md), [auth-and-secrets](../processes/auth-and-secrets.md) |
