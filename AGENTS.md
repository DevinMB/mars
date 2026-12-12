# MARS

Web console for Apache Flink SQL: FastAPI + SQLite/SQLAlchemy backend (`backend/`), React + Vite frontend (`frontend/`), and Flink 2.2.1 Docker stack (`flink/`, `remote-target/`).

## Where things live

| Path | What it holds |
|---|---|
| [map/AGENTS.md](map/AGENTS.md) | System map: verified entity cards, process flows, and change-impact index |
| `backend/app/` | FastAPI app, SQLAlchemy models, Flink REST & SQL Gateway clients, scheduler, batch worker |
| `backend/alembic/` | Schema migrations (single head; CI runs `alembic check`) |
| `backend/tests/` | Unit tests (`tests/`) and Flink integration tests (`tests/integration/`) |
| `frontend/src/` | React SPA (`pages/`, `components/`, `lib/api.js`) served from `backend/static/` in Docker |
| `flink/`, `remote-target/` | Flink cluster images, configs, and remote-cluster Compose templates |
| `docs/` | Operator guides ([deployment](docs/deployment.md), [connectors](docs/connectors.md), [development](docs/development.md)) |
| [ROADMAP.md](ROADMAP.md) | Shipped capabilities vs planned work (do not treat planned items as implemented) |

## Route by task

| If you are | Go to |
|---|---|
| Orienting on entities, invariants, or name collisions | [map/AGENTS.md](map/AGENTS.md) |
| Planning a code edit ("what else moves?") | [map/effects/CONTEXT.md](map/effects/CONTEXT.md) |
| Running tests, lint, migrations, or browser smoke checks | [docs/development.md](docs/development.md) |
| Checking security boundaries, auth, or secret handling | [SECURITY.md](SECURITY.md) |
| Checking deployment, backups, moves, or rolling upgrades | [docs/deployment.md](docs/deployment.md) |

## Verification commands

```bash
cd backend && ruff check app tests && python -m pytest tests --ignore=tests/integration
python -I map/_tools/links.py .
```

## Rules

- Do not read the whole repo or all cards at once; open `map/AGENTS.md` -> hub -> only the card(s) you need.
- Never copy source behavior into docs or cards; cite `path:line` and keep code as the source of truth.
- Any SQLAlchemy model change requires an Alembic migration verified with `alembic check`.
- Keep `backend/Dockerfile` base images Dependabot-friendly; CI runs backend tests on Python 3.12 and builds the frontend on Node 24 LTS.
