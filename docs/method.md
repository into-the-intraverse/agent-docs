# How the main test works

## One task

A task is made from a real change in the project's history. The agent gets the project **before** that change and an ordinary request from a colleague. The request does not hint that a rule or an earlier decision exists.

Fields of a task file:

| Field | Meaning |
|---|---|
| `request`, `request_ru` | the request; the agent sees only the English one |
| `facts` | everything one needs to know from the project; only the `fact` setup gets it |
| `must` | requirements for the result, each with its source and an exact quote |
| `wrong` | real mistakes |
| `source` | the change the task was made from |

Kinds: `past_decision` (asks for something cancelled), `why` (why it is done this way), `impact` (what else is affected), `rule` (a written rule applies), `cross_team` (a text that involves several teams).

## Setups

| Name in the data | What the agent has |
|---|---|
| `none` | code only, no documents and no history |
| `grep` | code, documents, history of changes; tools Grep, Glob, Read |
| `fact` | the same as `grep`, plus the text of `facts` in the request |
| `nowiki` | personal project: the same as `grep`, without the wiki |
| `rules` | `grep` plus a reminder in `CLAUDE.md`: [text](../prompts/boundary_rules.txt) |
| `check` | `grep` plus a second step, a self-check: [text](../prompts/boundary_check.txt) |
| `slice` | `grep`, but documents and history of one team only |
| `graph` | `grep` plus the graph: [text](../prompts/boundary_graph.txt) |
| `empty`, `lost`, `marked` | states of the base in the cancelled-decision test: neither decision is there; only the old one; both, with the old one marked. `grep` there means both, without a mark |

### What the agent is told

In every setup except `none` the folder has a `CLAUDE.md`, which Claude Code always loads. For Cataclysm: DDA it says:

> The game is in `code/`: C++ in `src/`, game data in `data/json/`, documentation in `doc/`. `history/` holds the finished pull requests with their reasons, rejected alternatives and discussion, one file each. Changes have to follow what the project has already decided and written down.

PostHog has a similar text, which also loads the project's own `AGENTS.md`. The texts for all projects are `KNOWLEDGE` and `FOLLOW` in [boundary_base.py](../src/race/boundary_base.py).

So the difference between `none` and `grep` is the records, the search **and this instruction** together. On the public projects 237 of 238 search runs looked into the history. We did not run the main test without the instruction.

All setups can edit files. None can run code or reach the internet. The common instruction: [boundary_all.txt](../prompts/boundary_all.txt).

`none` removes documents and history together. The test does not say which of the two matters more.

## Projects

| | Snapshot | History | Approximate amount of text |
|---|---|---|---|
| Cataclysm: DDA | `3a3bdf0b` | 56,200 changes | 30M tokens: code, game data and documentation |
| PostHog | `68f233c0`, website `a6a63ffa` and 4 SDKs | 102,574 changes | 118M tokens: 108M of code, 10M of documentation |
| Personal project | closed | commits and tasks | 0.4M tokens |

The public snapshots are from before 15 October 2026. The history contains only changes closed before that date.

For the personal project the amount of text is estimated from file sizes. For the public projects it was measured on 28 December 2026 from the snapshots, with an OpenAI tokenizer; Claude's may differ by 20–30%. It leaves out the history of changes and the SDKs, and for PostHog also data files and test snapshots. Earlier versions of this page said 20M and 70M. What those figures counted is not recorded.

## How the tasks were made

1. Opus agents wrote tasks from the project history: [brief](protocol/brief.md). They were told not to aim at making search fail.
2. Other Opus agents first solved each task themselves, then compared and corrected: [brief](protocol/review-brief.md).
3. A human looked at 10 tasks and rejected 7, because the requests sounded unnatural: [the answers](protocol/user_review.md).
4. All requests were rewritten in that person's manner: [brief](protocol/rewrite-brief.md). This is `tasks_v2`.
5. A fresh agent reviewed the new version: [brief](protocol/review-v2-brief.md). No human checked it.
6. The files were frozen: hashes are in [`data/boundary/frozen`](../data/boundary/frozen). The runs started after that.

One of the first 150 tasks was dropped, which leaves 149. The personal project and Cataclysm: DDA were also run with the first, more precise wording: see table 10.

## Scoring

The Opus judge sees the request, the agent's edits and its answer. It is not told the setup, although facts in the answer may give it away. For each requirement it answers "yes", "no" or "not applicable": [prompt](../prompts/boundary_judge_v2.txt).

- **Fully solved** (`solved`): all applicable requirements are met and there are no mistakes.
- **Share of requirements** (`share`): how many of the applicable requirements are met.

Intervals: the two runs of a task are averaged, then tasks are drawn with replacement 10,000 times. The middle 90% is shown.

## What was decided before and what after

| Decision | When |
|---|---|
| "Enough": at least 90% of the setup with facts | before the runs |
| Apply this threshold to the **share of requirements** | before the runs; recorded in the log, not spelled out in the plan |
| Use fully solved tasks as the headline number, because it is stricter | after the results; both were computed from the start |
| Rewrite the requests and add "not applicable" | after the first runs, before the runs of the second version |
| The graph is useful: +10 and the interval above zero | before the graph runs, but only in a private conversation |
| Test the graph on the team where search is weakest | after the results; that is why search was run again there |
| Cross-team tasks as a separate group for the graph | after the results |
| A mark is useful: +10 and the interval above zero; an old record is worse than none: the interval below zero | before the runs |
| Causes of failures and their grouping | after the results |

**Deviation from the plan.** The plan asked for 60 tasks per project, and for more tasks if an interval crosses the threshold. The personal project has 30 and PostHog has two sets of 30. By share of requirements the threshold is not crossed. By fully solved tasks it is, but we added no tasks and call the question open.

Plans written before the runs: [main test](protocol/plan-main-test.md), [Space Station 14 test](protocol/plan-working-agent.md). Notes made along the way: [log excerpts](protocol/log-excerpts.md). The plans and hashes have no public timestamp. You have to take our word that they came before the results.
