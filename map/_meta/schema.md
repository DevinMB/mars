# System map schema

Closed set of node types for `map/`. File names use lowercase `kebab-case.md`.

## Node types

| `type:` | Folder | Template | Purpose |
|---|---|---|---|
| `object` | `map/objects/<cluster>/` | `../_templates/object.md` | Durable noun: DB model, config artifact, or runtime contract |
| `process` | `map/processes/` | `../_templates/process.md` | End-to-end runtime movement across nouns |

## Frontmatter fields

Every card carries YAML frontmatter:

- `type`: `object` or `process`
- `title`: short human title used by `_tools/index.py`
- `description`: one-line summary for generated `_index.md`
- `cluster` (`object` only): `pipelines`, `execution`, or `platform`
- `universe`: `live`, `leftover`, or `ghost`
- `status`: `stub`, `verified`, or `stale`
- `entity` (`object` only): owning source file path relative to repo root
- `consumes` / `produces` (`process` only): list of relative `.md` links to object cards
- `verified_at`: ISO date (`YYYY-MM-DD`) required when `status: verified`
- `verified_ref`: short git commit SHA required when `status: verified`

## Required sections

- **Object cards:** one-sentence summary (including product vs code names), `Why this shape`, `Shape` (with `path:line` citations), `Connected to` (`owns`, `owned-by`, `joins`, `looks-like-but-is-not`), `If you change this` (`Hits`, `Does not hit`), `Surfaces`, `See`.
- **Process cards:** one-sentence summary, `Input -> Movement -> Output`, `Why this shape`, `Steps` (with `path:line` citations), `If you change this` (`Hits`, `Does not hit`), `Surfaces`, `See`.
