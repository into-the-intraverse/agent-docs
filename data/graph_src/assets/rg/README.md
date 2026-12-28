# `.rg/` — local research graph

A small, dependency-free research graph for iterative research. It records ideas and
results as **nodes** and their relations as **edges**, so work isn't silently repeated
across a long session or between sessions. Pure Python 3 standard library + SQLite.

## Layout

```
.rg/
├── rg.py           # the CLI (run everything through this)
├── schema.sql      # database schema (applied by `rg.py init`)
├── graph.db        # the SQLite database (created on init; gitignored by default)
├── server.py       # local web visualization (stdlib only)
├── web/            # the dashboard (vanilla HTML/CSS/JS, offline)
├── selftest.py     # smoke test
├── README.md       # this file
└── INSTRUCTIONS.md # full reference for the agent
```

## Quick start

```bash
python3 .rg/rg.py stats                       # overview
python3 .rg/rg.py check "an idea in a sentence"   # find similar prior work FIRST
python3 .rg/rg.py add-node --type hypothesis --title "…" \
    --body "…" --outcome "…" --status refuted --confidence 0.7
python3 .rg/rg.py add-edge --from <id> --to <id> --kind derived_from
python3 .rg/rg.py list --sort recent
python3 .rg/server.py                         # open the visualization (localhost)
```

Add `--json` to any command for machine-readable output.

## Most-used commands

| Command | What it does |
|---|---|
| `check "<text>"` | Find similar nodes before doing new work |
| `add-node …` | Record an idea/result (deduplicated automatically) |
| `add-edge --from --to --kind` | Link two nodes |
| `stats` / `list` | Orient / browse (`list --tag X` / `--min-confidence` / `--max-confidence` to filter) |
| `get <id>` / `neighbors <id>` | Inspect a node and its surroundings |
| `serve` | Web visualization |

Run `python3 .rg/rg.py --help` or `python3 .rg/rg.py <command> --help` for details, and
see `INSTRUCTIONS.md` for the full reference and workflow.

## Verify the install

```bash
python3 .rg/selftest.py
```

## Notes

- The database lives at `.rg/graph.db` and is resolved relative to `rg.py`, so commands
  work from any directory in the project.
- By default the `.gitignore` ignores `graph.db` (the data) but keeps the tool code under
  version control. Remove the `.rg/graph.db` lines from `.gitignore` if you want to commit
  the graph itself.
- Everything is local: no network calls, no external dependencies. The visualization binds
  to `127.0.0.1` only.
