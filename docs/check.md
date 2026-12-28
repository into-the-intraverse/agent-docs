# How to check and repeat

## Recompute the tables

You need Python 3.12 or newer and nothing else. It takes about 10 seconds.

```
python verify.py
```

The script compares the task hashes, computes the tables from the scores and writes [tables.md](tables.md). It ends with an error if a task was changed after freezing, or if runs or scores are missing.

## Read a task and an answer

| What | Where |
|---|---|
| Tasks | `data/boundary/<project>/<set>/tasks_v2/<id>.json` |
| The reviewer's corrections | same place, `review_v2.json`; for the `age_*` sets it is `review.json` |
| Runs: answer, edits, tool calls, price | `data/boundary/<project>/{v2,fresh,graph,age,main}.jsonl` |
| Verdict on each requirement | next to them, `*_scores.jsonl` |
| Causes of failures | `diagnosis_v2*.json` |
| Graph | `data/boundary/posthog/graph/{nodes,edges}.jsonl` |
| Questions about documents, Space Station 14 | `data/erb`, `data/ss14` |

The order of `must` and `wrong` in a score is the same as in the task. `null` means "not applicable".

Show one answer with its score:

```
python -c "import json;k=('cd_age_01','lost',0);[print(json.dumps(r,ensure_ascii=False,indent=1)) for f in ('age','age_scores') for r in map(json.loads,open(f'data/boundary/cdda/{f}.jsonl',encoding='utf-8')) if (r['task'],r['arm'],r['repeat'])==k]"
```

**The most useful check:** take 20 random runs, hide the scores, give your own and compare.

## Repeat the runs

This was **not tested from scratch** on a clean machine. You need `uv`, `git`, and `gh` and `claude` logged in. The code was written on Windows for a Claude Code subscription: it refuses to work if `ANTHROPIC_API_KEY` is set. At list prices the main test cost about $0.36–0.50 per run.

1. Clone the projects with `git clone -c core.autocrlf=false -c core.longpaths=true ...`. Without these settings Windows changes line endings and long paths may not fit. The folders are `data/boundary/cdda/code`, `data/boundary/posthog/code`, `data/boundary/posthog/site`, and `sdk-js`, `sdk-python`, `sdk-ios` and `sdk-android` in `data/boundary/posthog`:

   | Repository | Commit |
   |---|---|
   | CleverRaven/Cataclysm-DDA | `3a3bdf0b682295c9c492ce3e0e72011c74ff8604` |
   | PostHog/posthog | `68f233c02ed5587734857836a08e9718c1ccb514` |
   | PostHog/posthog.com | `a6a63ffacc62b43bd2fd71c1c27477e96646a128` |
   | PostHog/posthog-js | `64a2b363329cb7cfa7c24671a1c7f25fb2bb4576` |
   | PostHog/posthog-python | `a49648e0a0f9842914df91c3d2790ad9e4edca71` |
   | PostHog/posthog-ios | `835f624c2618d72d73650d0ed0029325232f5b0a` |
   | PostHog/posthog-android | `d9004788beeb4e362fa645945e96d34c0fa0a5a8` |

2. Export the history: `uv run python -m race.pr_export CleverRaven/Cataclysm-DDA data/boundary/cdda/prs`, and the same for PostHog. Then turn it into files:

   ```
   uv run python -c "from pathlib import Path; from race.boundary_base import write_history; print(write_history('cdda', Path('data/boundary/cdda/history')))"
   ```

3. Create the working folders: `uv run python -m race.boundary_cli slots cdda --count 4`. Repeat with `--variant code` for the `none` setup and with `--variant slice` for `slice` (PostHog only).
4. Run into a new log, so that you do not append to ours:

```
uv run python -m race.boundary_cli ask cdda --tasks tasks_v2 --name mine --arms none fact grep --repeats 2 --ids cd_bal_01 cd_bal_02
uv run python -m race.boundary_cli score cdda --tasks tasks_v2 --name mine
```

Without `--ids` it takes all sets of the project at once, including `fresh` and `age`.

The `graph` setup cannot be repeated this way: it needs the built graph database and a server configuration, and only the nodes and edges are here. `src/race/boundary_graph.py` shows how the graph was built.

The history may have changed, because people edit and delete comments. Compare your folder with ours by the git tree hash, `git rev-parse "HEAD^{tree}"` in the working folder:

| Folder | Tree |
|---|---|
| cdda, full | `531cb7fb5c96b0608ba73c54cf113ebc4c4d7027` |
| cdda, code | `1b1b1111bf9e6c9c5194e3ce503d35fe692fe472` |
| posthog, full | `e11dce157c1ebcb557220ec56ad141cd192dd893` |
| posthog, code | `11d89124a8f891db5e07e09a12cd87d83f1ef1ef` |
| posthog, slice | `ec2980feab48e62a866c84362065ffa818ceaf2c` |

Tests of the code itself: `uv run pytest`. They create temporary git repositories. If you sign your commits, the signing agent must be running.
