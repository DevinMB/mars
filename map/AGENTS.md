# MARS System Map

Walkable edit graph for the MARS codebase. Source files stay the source of truth; cards cite `path:line` and record load-bearing invariants and first-order change impact.

## Product vs code name collisions

| Product / UI term | Code / DB entity | Owning source |
|---|---|---|
| Cluster | `Target` (`targets` table, `/api/targets`) | `backend/app/models.py` |
| Sources & Sinks / Catalog table | `CatalogEntry` (`catalog_entries`, `/api/catalog`) | `backend/app/models.py` |
| Outside system (pipeline map) | `ExternalEndpoint` (`external_endpoints`) | `backend/app/models.py` |
| Bulk action / Rolling upgrade batch | `BatchOperation` (`batch_operations`, `/api/batches`) | `backend/app/models.py` |
| Job moves ready / Shared storage | `SharedStorage` check (`shared_storage.py`) | `backend/app/shared_storage.py` |
| AI assistant / Drafting model | `AiProvider` (`ai_provider`, `ai.py`, `drafting.py`) | `backend/app/models.py` |

## Universes

- **live**: In force today. All cards under `objects/` and `processes/` unless marked otherwise.
- **leftover**: Present on disk, not the primary path. None currently mapped.
- **ghost**: Named in [ROADMAP.md](../ROADMAP.md) or [docs/roadmap-notes.md](../docs/roadmap-notes.md), not wired in code (e.g., concurrent batch moves, external secret providers, job/cluster rename). Never implement against roadmap prose as if shipped.

## Where things live

| Folder | What it holds |
|---|---|
| [CONTEXT.md](CONTEXT.md) | How to walk, maintain, and verify this map |
| [_meta/schema.md](_meta/schema.md) | Closed node types, frontmatter rules, and naming |
| [objects/CONTEXT.md](objects/CONTEXT.md) | Noun cards grouped by editing domain (`pipelines/`, `execution/`, `platform/`) |
| [processes/_index.md](processes/_index.md) | Generated index of runtime verb cards |
| [effects/CONTEXT.md](effects/CONTEXT.md) | Change-impact index: open before editing |
| `_templates/` | Blank starters (`object.md`, `process.md`) |
| `_tools/` | `links.py` (link & pointer checker) and `index.py` (regenerates `_index.md`) |

## Route by question

| Question | Go to |
|---|---|
| What is X and what breaks if I edit its shape? | [objects/CONTEXT.md](objects/CONTEXT.md) |
| How does operation Y run end to end? | [processes/_index.md](processes/_index.md) |
| I am about to change Z — which cards must I read first? | [effects/CONTEXT.md](effects/CONTEXT.md) |
