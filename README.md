# How a coding agent uses a project's written knowledge

Test results: what helps an AI agent work in a large project it has not seen before. We compared the written records themselves, plain text search, a wiki, a knowledge graph and RAG. The tasks, the agent's answers, the scores and the code are here. One exception: for a closed personal project only the scores are included.

All tables can be recomputed with one command and no model calls:

```
python verify.py
```

The tests ran on 23–25 December 2026. Claude Sonnet 5.6 did the work, Claude Opus judged it.

## Goal

**The question:** what is the simplest way to store a project's knowledge that is enough for a coding agent, and at what point does it need a wiki, RAG or a knowledge graph?

**Why we asked.** Graphs and RAG are often recommended for agents by default. They take extra setup and have to be kept up to date, and a graph can be expensive to build. We wanted to know whether that pays off in real development work: changing balance, fixing bugs, following project rules, not repeating an idea that was already rejected.

**How we looked for the answer.** In the main test we started with plain files and text search, and set in advance what counts as "enough": at least 90% of what the agent achieves when it is handed every fact it needs. A more complex tool had to beat plain search to be worth its cost. We looked at three situations: a small personal project, a company with an SDK and many services, and a large game.

**The answer:**

| Situation | What our data supports |
|---|---|
| Small personal project | Files and plain search. The wiki made no visible difference: 80% with it, 78% without |
| Large game | Files, the history of changes and plain search |
| Company with an SDK and services | The same. A graph showed no clear gain on one team's tasks. Work across teams is still an open question |

Not every tool was tried everywhere. RAG was not tested on work tasks in any of the three, the wiki only in the personal project, and the graph only on one PostHog team.

In all three, search passed the threshold by share of requirements met. By fully solved tasks, a stricter measure, the result is too close to call. So the answer is "start simple and measure", not "simple is always enough".

We did not find the point where plain search stops being enough. In our largest project, about 70M tokens of text, it still passed the threshold by share of requirements. But one team's tasks there showed a clear gap in full solutions: 68% with search, 83% with the facts handed over.

## Findings

1. **What matters most is that the knowledge is written down and the agent knows where it is.** With documents, decision history, plain search and a short instruction the agent fully solved 79% of the tasks. With the code alone it solved 40%.
2. **Plain search comes close to the ceiling, but does not reach it.** When we hand the agent every fact it needs, it solves 88%. The gap is 9 points, 90% interval 4 to 14.
3. **The agent more often read the right thing and did not apply it than failed to find it.** Of 63 runs that were not fully solved, 25 against 13. Another 23 come from the test itself. This is not true everywhere: in the large game, search failed about as often, 7 against 6.
4. **When you cancel a decision, write down what replaced it.** This gave +40 points (+25 to +55). An "outdated" mark on the old record showed no benefit.
5. **The graph gave no clear gain:** +2 points (−3 to +7), and it cost $179 to build. There is a hint that it helps on cross-team tasks, but we had only 9 of them.
6. **A wiki without access to its sources was the weakest option** on questions about documents. With access it nearly catches up with search.

In practice: start with text files, recorded decisions and plain search. Add more when a measurement on your own tasks shows that search does not find what is written down.

**What we did not prove:** that graphs or RAG are useless in general, or that you will see the same in your company. Where they could have won is described in [limitations](docs/limits.md).

## Main test

149 work requests from three projects, two runs per setup. The agent sees the project as it was before the real change, and edits files. It cannot run code.

| Project | Tasks | Code only | Code, records and search | Facts handed over |
|---|---|---|---|---|
| All | 149 | 40% | 79% | 88% |
| Author's personal project (closed) | 30 | 32% | 80% | 90% |
| [Cataclysm: DDA](https://github.com/CleverRaven/Cataclysm-DDA), a large open-source game | 59 | 43% | 82% | 90% |
| [PostHog](https://github.com/PostHog/posthog), tasks from the whole company | 30 | 37% | 82% | 87% |
| PostHog, tasks of one team | 30 | 47% | 68% | 83% |

The table shows the share of tasks solved **fully**: every applicable requirement is met and there are no mistakes.

In the search setup a short `CLAUDE.md` says where the records are and asks the agent to follow earlier decisions: [the text](docs/method.md#what-the-agent-is-told). The code-only setup does not get it. Such a line seems to matter by itself: [in an earlier test](docs/earlier-tests.md) it raised rule-following from 62% to 97%.

The personal project's records include a wiki. Without it search gives 78%.

The personal project's data is closed, so you cannot check it. Without it the result is the same: 42%, 79% and 87% on 119 tasks.

**Threshold set in advance:** search is "enough" if it gives at least 90% of the result with facts handed over.
- By share of requirements met, the measure the threshold was set for, it passed in all four sets.
- By fully solved tasks, a stricter measure, **the question stays open**: search reached 89.7% of the result with facts, and the interval crosses the threshold.

### Where records help most

| Kind of task | Tasks | Code only | Search | Facts handed over |
|---|---|---|---|---|
| Asks for something already tried and cancelled | 30 | 7% | 75% | 82% |
| "Why is it done this way?" | 20 | 45% | 93% | 90% |
| A change affects other places | 49 | 48% | 81% | 88% |
| A written rule applies | 30 | 58% | 78% | 92% |
| A text that involves several teams | 20 | 40% | 68% | 90% |

### Why tasks with search were not fully solved

63 runs of 298:

| Cause | Runs |
|---|---|
| Read the right thing but did not apply or mention it | 25 |
| The test itself: disputable requirement, judge's error, model refusal | 23 |
| Search: did not look, did not find, or found only part | 13 |
| Unclear | 2 |

A model named the causes when it reviewed the failures. This is an opinion, not a measurement. [Table 6](docs/tables.md) splits the causes by project.

We tried three remedies on 60 new tasks: a reminder in the instructions, a separate self-check step, and a knowledge base cut down to one team (on 30 of them). We saw no clear benefit. But search already solved 87–92% there, so there was little room to improve.

## Cancelled decisions

30 real decisions from Cataclysm: DDA that the project later cancelled. The requests stay the same, only the content of the knowledge base changes. 60 runs per state.

| What is written down | Fully solved | Repeated the cancelled decision |
|---|---|---|
| Nothing | 57% | 32% |
| Only the old decision | 50% | 47% |
| Old and new | **90%** | **2%** |
| Old and new, old one marked | 90% | 0% |

- Writing down the replacement: +40 points (+25 to +55).
- Marking the old record: 0 (−8 to +8). There was little room left to improve, so a benefit could have been missed.
- Only the old decision against nothing: the agent repeats the cancelled decision more often, +15 (+3 to +27). For solved tasks the difference is not proven: −7 (−17 to +3).

The tasks were chosen so that the old and the new decision lead to different results. Expect a smaller gain in everyday work.

Every record here had a date and a number. Documents without dates may behave differently.

## Knowledge graph

We tested the [research-graph](https://github.com/bytes-have-feelings/research-graph) tool on the tasks of one PostHog team, where search was weakest, and on 30 new ones. The agent kept all the files; the graph came on top.

| Tasks | Search | Search and graph | Difference, 90% interval |
|---|---|---|---|
| All 60 | 79% | 81% | +2 (−3 to +7) |
| 30 hard ones | 72% | 68% | −3 (−12 to +5) |
| 30 new ones | 87% | 93% | +7 (+2 to +12) |
| 9 cross-team ones, singled out **after** the runs | 67% | 78% | +11 (0 to +22) |

We set the bar before the runs: at least +10, with the interval above zero. It was not reached.

The nine cross-team tasks are 14 solved runs of 18 against 12. For the hard tasks we ran plain search again alongside the graph. For the new ones we used the search runs from the same evening.

Keep in mind: the agent followed graph edges in only 17 of 120 runs. We wrote the instructions for building and reading the graph; its author took no part in the test. The graph itself is in [`data/boundary/posthog/graph`](data/boundary/posthog/graph), so you can judge its quality.

## Earlier tests

| Test | Result |
|---|---|
| 120 questions about 400 documents of a fictional company | haiku.rag 98.3%; grep, BM25 and graph 97.5% each; wiki with sources 93.3%; wiki without them 72.5% |
| 36 questions about the Space Station 14 documentation | grep 34, wiki 33 |
| Does the agent follow the rules while it writes code? | no documentation 44%; documentation present 62%; the same plus one line about it in the instructions 97% |
| The same after long work and context compaction | no decline |

Details and caveats: [docs/earlier-tests.md](docs/earlier-tests.md).

## How to check this

| To do this | Look here |
|---|---|
| Recompute the numbers | `python verify.py`, output in [docs/tables.md](docs/tables.md) |
| Understand the test design | [docs/method.md](docs/method.md) |
| Find the weak spots | [docs/limits.md](docs/limits.md) |
| Read a task and an answer, repeat a run | [docs/check.md](docs/check.md) |
| See what comes from others and under which terms | [NOTICE.md](NOTICE.md) |

The most useful things to check are the **requirements in the tasks** and the **judge's verdicts**. A model made those decisions, and the tables would not show a mistake there.

## Licence

[MIT](LICENSE) for our code, texts and results. Material from other projects keeps its own licence: [NOTICE.md](NOTICE.md).
