# Research Graph — full reference (`.rg/`)

A local, append-only research graph for iterative research. It exists so you **never
silently repeat an approach that was already tried**. Every command is `python3 .rg/rg.py
<command>`; add `--json` to any command for machine-readable output (valid JSON even on
error, e.g. `{"error": "..."}`). The database is `.rg/graph.db`; commands work from any
directory because the path is resolved relative to the script.

---

## The core loop

1. **Orient** at the start of a session:
   `python3 .rg/rg.py stats` and `python3 .rg/rg.py list --sort recent`.
2. **An idea occurs** → `python3 .rg/rg.py check "<idea in one sentence>"` **before doing
   any work**. If something similar is `refuted`/`confirmed`/`abandoned`, reuse its
   `outcome` and skip the work. If `check` finds nothing relevant, the idea is new.
3. **It's new** → test it → record the result with `add-node` (include `--outcome` and a
   final `--status`) → link it with `add-edge` to whatever it grew from.
4. **It's a dead end** → record it with `--status abandoned` (or `--type dead_end`) and an
   `--outcome` saying *why*, so neither you nor a future session revisits it.
5. **Periodically** inspect structure with `neighbors` around key nodes, and use the web
   visualization (`python3 .rg/server.py`) to see the whole search.

The discipline that makes this valuable: **check before work, record after work.**

---

## Vocabulary

### Node types (`--type`)
| type | use it for |
|---|---|
| `hypothesis` | an idea/approach you are about to test or have tested |
| `finding` | an established fact or result you learned |
| `dead_end` | an approach proven not to work / not worth pursuing |
| `question` | an open question to resolve later |
| `artifact` | a produced thing (a file, dataset, script, output) worth referencing |
| `note` | a general observation that doesn't fit the above |

The vocabulary is open — you may introduce other type strings if needed.

### Statuses (`--status`)
| status | meaning |
|---|---|
| `open` | not yet resolved (default) |
| `confirmed` | hypothesis held / result verified |
| `refuted` | hypothesis disproven |
| `inconclusive` | tested but no clear answer |
| `abandoned` | deliberately stopped pursuing (record *why* in `--outcome`) |
| `deleted` | soft-deleted: hidden from check/search/list/stats but kept in get/export (set via `delete-node`, reversed by `undelete-node`) |

### Confidence (`--confidence`)
`--confidence` is your own honest 0–1 belief in a node's information — set it as you genuinely judge (never a fixed default), trust a node you read in proportion to it, and `update-node` it up or down as your conviction shifts while you reason.

### Edge kinds (`--kind`)
| kind | source → target meaning |
|---|---|
| `derived_from` | this node grew out of that earlier node |
| `contradicts` | this node's result contradicts that one |
| `supports` | this node supports/corroborates that one |
| `refines` | this node is a more precise version of that one |
| `duplicate_of` | this node restates that one |
| `blocks` | this node blocks progress on that one |
| `depends_on` | this node depends on that one |
| `related_to` | loose association |
| `answers` | this finding answers that question |

Edge kinds are also open-ended (no enforced constraint).

---

## Commands

### `check "<text>" [--type T] [--limit N]`
Full-text search for prior nodes similar to an idea you're considering. **Call this
before testing anything.** Returns the top matches with their status/outcome.
```bash
python3 .rg/rg.py check "use a greedy ordering to cut the search space" --json
```
```json
[
  {"id": "rg_1a2b3c4d5e6f", "type": "hypothesis", "title": "Greedy ordering of candidates",
   "status": "refuted", "outcome": "Greedy got stuck in local optima on cases 3,7",
   "confidence": 0.8, "score": -3.21}
]
```
An empty list (`[]`) means nothing similar — proceed, then record what you find. Lower
`score` = stronger match.

### `add-node --type T --title "…" [--body …] [--outcome …] [--status S] [--confidence F] [--tags a,b,c] [--meta '<json>']`
The most frequent command. Records a node. **Dedup-protected:** the id is derived from a
normalized hash of `type+title+body`, so re-recording the same idea returns the existing
node with `already_exists: true` rather than duplicating it.
```bash
python3 .rg/rg.py add-node --type hypothesis \
  --title "Greedy ordering of candidates" \
  --body "Order candidates by descending weight, take first feasible." \
  --outcome "Stuck in local optima on cases 3 and 7." \
  --status refuted --confidence 0.8 --tags greedy,ordering --json
```
```json
{"id": "rg_1a2b3c4d5e6f", "type": "hypothesis", "title": "Greedy ordering of candidates",
 "status": "refuted", "confidence": 0.8, "already_exists": false, "...": "..."}
```
If it already existed:
```json
{"id": "rg_1a2b3c4d5e6f", "status": "refuted", "outcome": "Stuck in local optima …",
 "already_exists": true, "...": "..."}
```

### `update-node <id> [--title …] [--body …] [--outcome …] [--status S] [--confidence F] [--tags …] [--meta '<json>']`
Update a node that started `open` and now has a result. Only the flags you pass change;
`updated_at` is bumped. (`--tags`/`--meta` replace the stored value.)
```bash
python3 .rg/rg.py update-node rg_1a2b3c4d5e6f --status confirmed \
  --outcome "Held after fixing the tie-break." --confidence 0.9
```

### `edit-node <id> [--title …] [--body …] [--outcome …] [--status S] [--confidence F] [--tags …] [--meta '<json>']`
Alias of `update-node` — edit a node's content in place. The id and dedup hash never
change, so edges keep pointing at it.
```bash
python3 .rg/rg.py edit-node rg_1a2b3c4d5e6f --body "Clarified the method."
```

### `delete-node <id> [--hard]`
Soft-delete by default (append-only friendly): sets status to `deleted` and hides the node
from `check`/`search`/`list`/`stats`, but keeps it in `get`/`export`/the web viewer so the
record of *why* it was wrong survives. `--hard` truly removes the row (its edges cascade).
Reverse a soft-delete with `undelete-node <id>`.
```bash
python3 .rg/rg.py delete-node rg_1a2b3c4d5e6f          # soft, recoverable
python3 .rg/rg.py delete-node rg_1a2b3c4d5e6f --hard   # gone for good
python3 .rg/rg.py undelete-node rg_1a2b3c4d5e6f        # restore a soft-delete
```

### `add-edge --from <id> --to <id> --kind K [--note "…"]`
Link two nodes. **Idempotent** — re-adding the same `(from, to, kind)` does nothing.
```bash
python3 .rg/rg.py add-edge --from rg_9f8e7d --to rg_1a2b3c --kind derived_from \
  --note "tried the greedy idea after the brute-force was too slow" --json
```
```json
{"source": "rg_9f8e7d", "target": "rg_1a2b3c", "kind": "derived_from",
 "created": true, "already_exists": false}
```

### `search "<text>" [--type T] [--status S] [--limit N]`
General full-text search across the graph (broader than `check`; supports a status
filter). Falls back to a recent listing if the query has no usable terms.

### `get <id>`
Full node plus its incoming and outgoing edges (its immediate neighborhood).
```bash
python3 .rg/rg.py get rg_1a2b3c4d5e6f --json
```

### `neighbors <id> [--depth D] [--kind K]`
Breadth-first walk around a node to depth `D` (default 1), optionally restricted to one
edge `--kind`. Shows the branch of reasoning surrounding an idea.
```bash
python3 .rg/rg.py neighbors rg_1a2b3c4d5e6f --depth 2 --json
```
```json
{"root": "rg_1a2b3c4d5e6f", "depth": 2,
 "neighbors": [{"id": "rg_9f8e7d", "type": "hypothesis", "status": "open",
                "title": "Brute-force baseline", "distance": 1}],
 "edges": [{"from": "rg_9f8e7d", "to": "rg_1a2b3c4d5e6f", "kind": "derived_from",
            "direction": "out"}]}
```

### `list [--type T] [--status S] [--tag X] [--min-confidence F] [--max-confidence F] [--limit N] [--sort recent|confidence]`
Browse nodes. When exploring the graph you can filter by `--tag X` (exact match against the
tags you saved on nodes) and by a confidence floor/ceiling — `--min-confidence`,
`--max-confidence`, or both together for a range. `--sort recent` (default) by last update;
`--sort confidence` by descending confidence.

### `stats`
Counters by type, by status, by edge kind, total edges, and last-updated time. Good for
orienting at the start of a session.
```bash
python3 .rg/rg.py stats --json
```
```json
{"nodes": 12, "edges": 9, "by_type": {"hypothesis": 7, "finding": 3, "dead_end": 2},
 "by_status": {"refuted": 5, "confirmed": 3, "open": 2, "abandoned": 2},
 "by_kind": {"derived_from": 6, "contradicts": 3}, "last_updated_iso": "2026-05-26 21:40:11",
 "schema_version": 1}
```

### `path --from <id> --to <id> [--kind K]`
Shortest chain of edges between two nodes — useful to see how one idea led to another.

### `export [--json | --dot]`
Dump the whole graph. `--json` (default) for backup/processing; `--dot` for Graphviz.

### `serve [--port 8765] [--no-browser]`
Launch the local web visualization (same as `python3 .rg/server.py`). Binds to
`127.0.0.1` only; tries the next ports if the chosen one is busy. Open the printed URL.

---

## Recommended workflow (worked example)

```bash
# Start of session — what do we know?
python3 .rg/rg.py stats
python3 .rg/rg.py list --sort recent --limit 10

# New idea — check the graph FIRST.
python3 .rg/rg.py check "memoize the subproblem on (i, mask)"
#   -> [] (nothing similar) → it's new, go test it.

# Tested it; it worked. Record it.
ID=$(python3 .rg/rg.py add-node --type hypothesis \
       --title "Memoize on (i, mask)" \
       --body "Cache results keyed by index and bitmask of used items." \
       --outcome "Cut runtime from 40s to 0.6s on the hard cases." \
       --status confirmed --confidence 0.9 --json | python3 -c "import sys,json;print(json.load(sys.stdin)['id'])")

# Link it to the brute-force idea it improved on.
python3 .rg/rg.py add-edge --from "$ID" --to rg_brutef0rce0 --kind refines

# Later, a related idea turns out to be a dead end — record so nobody retries it.
python3 .rg/rg.py add-node --type dead_end \
  --title "Compress the mask with run-length encoding" \
  --outcome "Decoding overhead erased the memory savings; net slower." \
  --status abandoned --confidence 0.85
```

---

## Anti-patterns (don't do these)

- **Don't start work without `check`.** The whole point is to not repeat tried ideas.
- **Don't create a finished node with no `--outcome`.** If a test is done, record what
  happened; an outcome-less node looks unexplored to the next session.
- **Don't create near-duplicate nodes** with reworded titles. Run `check`/`search` first;
  if it already exists, `update-node` it instead of adding a synonym.
- **Don't leave dead ends unrecorded.** An abandoned approach with no node will be
  rediscovered and re-attempted. Record it with `--status abandoned` and *why*.
- **Don't forget to link.** Isolated nodes lose the reasoning thread; use `add-edge`
  (`derived_from`, `refines`, `contradicts`, …) so the structure stays navigable.
- **Don't hand-edit `graph.db`.** Go through `rg.py` so dedup, FTS, and timestamps stay
  consistent.
