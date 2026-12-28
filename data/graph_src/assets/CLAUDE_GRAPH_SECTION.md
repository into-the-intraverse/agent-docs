## Research Graph (`.rg/`) — do not repeat tried ideas

This project has a local **research graph** at `.rg/` that records every idea you test
and how it turned out. Its purpose is to stop you from **re-testing approaches that were
already tried** and to carry the thread of an investigation across sessions. Treat it as
shared memory: read it before acting, write to it after acting.

> **THE RULE (this is the important part):** Before you test any new hypothesis, idea, or
> approach, FIRST run `python3 .rg/rg.py check "<the idea in a sentence>"`. If a similar
> node comes back with status `refuted`, `confirmed`, or `abandoned`, **do not redo that
> work** — rely on its recorded `outcome` instead. Check first, work second.

Said differently: **never start work on an idea you haven't `check`-ed.** If `check`
shows it was already settled, reuse the result rather than repeating the experiment. Only
if `check` finds nothing similar do you proceed to actually test it.

And after testing **anything**, record it so the next session (or the next you) benefits:

```bash
python3 .rg/rg.py add-node --type hypothesis --title "<short idea>" \
  --body "<what you tried>" --outcome "<what happened>" \
  --status <refuted|confirmed|inconclusive> --confidence <0-1>
```

`add-node` is dedup-protected: if the same idea was already recorded it returns the
existing node marked `already_exists` instead of creating a duplicate — another signal
that you've been here before.

Set `--confidence` as your own honest 0–1 belief in the result (never a fixed default),
trust each node you read in proportion to its confidence, and revise it up or down with
`update-node` as your conviction shifts.

Link a new node to whatever it grew out of:

```bash
python3 .rg/rg.py add-edge --from <new_id> --to <prev_id> --kind derived_from
```

**Start each session** by orienting yourself:

```bash
python3 .rg/rg.py stats              # counts by type/status, last activity
python3 .rg/rg.py list --sort recent # what you were last working on
```

### Command quick reference

| Command | Purpose |
|---|---|
| `check "<text>" [--type T] [--limit N]` | **Run before any new work** — find similar prior nodes |
| `add-node --type T --title "…" [--body …] [--outcome …] [--status S] [--confidence F] [--tags a,b] [--meta '<json>']` | Record an idea/result (dedup-protected) |
| `update-node <id> [--status …] [--outcome …] [--confidence F] …` | Fill in an outcome later |
| `edit-node <id> [--title …] [--body …] …` | Edit a node's content (alias of `update-node`) |
| `add-edge --from <id> --to <id> --kind K [--note …]` | Link two nodes (idempotent) |
| `search "<text>" [--type T] [--status S]` | Full-text search the graph |
| `get <id>` | Show a node with its edges |
| `neighbors <id> [--depth D] [--kind K]` | Walk the branch of reasoning around a node |
| `path --from <id> --to <id>` | Shortest chain between two nodes |
| `list [--type T] [--status S] [--tag X] [--min-confidence F] [--max-confidence F] [--sort recent\|confidence]` | Browse nodes; filter by tag or confidence range |
| `stats` | Counters + last update |
| `export [--json\|--dot]` | Dump the whole graph |
| `delete-node <id> [--hard]` | Soft-delete a node — hides it from check/search/list but keeps it in get/export; `--hard` removes it for good. `undelete-node <id>` restores a soft-delete |

Add `--json` to any command for machine-readable output (valid JSON even on error).

- **Node types:** `hypothesis`, `finding`, `dead_end`, `question`, `artifact`, `note`
- **Statuses:** `open`, `confirmed`, `refuted`, `inconclusive`, `abandoned`, `deleted`
- **Edge kinds:** `derived_from`, `contradicts`, `supports`, `refines`, `duplicate_of`,
  `blocks`, `depends_on`, `related_to`, `answers`

**Visualize** the graph in a local browser (offline, localhost only):

```bash
python3 .rg/server.py        # or: python3 .rg/rg.py serve
```

Full reference with examples and the recommended workflow: **`.rg/INSTRUCTIONS.md`**.
