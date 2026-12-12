# How to walk and maintain the MARS System Map

## Walking protocol (stay under ~8,000 tokens)

1. Start at [../AGENTS.md](../AGENTS.md) or [AGENTS.md](AGENTS.md).
2. Jump to [effects/CONTEXT.md](effects/CONTEXT.md) if planning a change, or [objects/CONTEXT.md](objects/CONTEXT.md) / [processes/_index.md](processes/_index.md) if orienting on a noun or verb.
3. Open only the 1–3 cards named for your task, then follow their `See` links directly into source code. Never read every card in `objects/` at once.

## Source-of-truth rules

- Code wins over comments, docs, and cards. If a card disagrees with source, fix the card.
- Every `status: verified` card must carry `verified_at:` (ISO date), `verified_ref:` (commit SHA), and `path:line` citations.
- If you change an entity or process and do not re-verify its card, set `status: stale` rather than leaving a false `verified` status.
- Never map planned features from [../ROADMAP.md](../ROADMAP.md) or [../docs/roadmap-notes.md](../docs/roadmap-notes.md) as `live`.

## Updating and checking the map

After adding or editing cards, regenerate indexes and check all links from the repository root:

```bash
python -I map/_tools/index.py map/objects/pipelines map/objects/execution map/objects/platform map/processes
python -I map/_tools/links.py .
```

Never hand-edit any `_index.md` file.
