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

**What the test measures.** Whether the agent finds what the project has written down and uses it, not how well it writes code in general. We chose tasks where project knowledge matters. In 96 of the 119 public tasks at least one requirement comes from the documentation or the history of changes. In the other 23 all of them come from the code.

**The answer:**

| Situation | What our data supports |
|---|---|
| Small personal project | Files and plain search. The wiki made no visible difference: 80% with it, 78% without |
| Large game | Files, the history of changes and plain search |
| Company with an SDK and services | The same. A graph showed no clear gain on one team's tasks. Work across teams is still an open question |

Not every tool was tried everywhere. RAG was not tested on work tasks in any of the three, the wiki only in the personal project, and the graph only on one PostHog team.

In all three, search passed the threshold by share of requirements met. By fully solved tasks, a stricter measure, the result is too close to call. So the answer is "start simple and measure", not "simple is always enough".

We did not find the point where plain search stops being enough. In our largest project, PostHog, with about 108M tokens of code and 10M of documentation plus the history, it still passed the threshold by share of requirements. But one team's tasks there showed a clear gap in full solutions: 68% with search, 83% with the facts handed over.

## Findings

1. **What matters most is that the knowledge is written down and the agent knows where it is.** With documents, decision history, plain search and a short instruction the agent fully solved 79% of the tasks. With the code alone it solved 40%. Part of this gap is built into the test: without the requirements that rest on the missing records, the code alone gives 52% and search still 79% on the 119 public tasks ([details](#how-much-of-the-gap-is-built-in)).
2. **Plain search comes close to the ceiling, but does not reach it.** When we hand the agent every fact it needs, it solves 88%. The gap is 9 points, 90% interval 4 to 14. On the 63 public tasks marked as needing documents it is 15 points: 71% against 87%.
3. **The agent more often read the right thing and did not apply it than failed to find it.** Of 63 runs that were not fully solved, 25 against 13. Another 23 come from the test itself. This is not true everywhere: in the large game, search failed about as often, 7 against 6.
4. **When you cancel a decision, write down what replaced it.** This gave +40 points (+25 to +55). An "outdated" mark on the old record showed no benefit.
5. **The graph gave no clear gain:** +2 points (−3 to +7), and it cost $179 to build. There is a hint that it helps on cross-team tasks, but we had only 9 of them.
6. **A wiki without access to its sources was the weakest option** on questions about documents. With access it nearly catches up with search.

In practice: start with text files, recorded decisions and plain search. Add more when a measurement on your own tasks shows that search does not find what is written down.

**What we did not prove:** that graphs or RAG are useless in general, or that you will see the same in your company. Where they could have won is described in [limitations](docs/limits.md). The large game here is an open-source one, not an AAA project, and access rights, non-programmers, binary assets and the cost of keeping the records up to date were not tested.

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

### How much of the gap is built in

The code-only setup has no documents and no history. Yet some requirements ask it to edit a document that was removed, or to say that something was already tried. We left out the 36 that cannot be met without these records, and kept all 119 public tasks. Another 15 also concern documents or history but can be met without them, for example by saying that a document has to be updated. They still count.

| Public tasks, fully solved | Code only | Search | Facts handed over |
|---|---|---|---|
| All requirements | 42% | 79% | 87% |
| Without requirements that rest on the missing records | 52% | 79% | 89% |

### Where documents are really needed

Each task file has a mark, `needs_docs`: the code alone is not enough. It is not exact: 36 of the 56 tasks without it also have a requirement that comes from the documentation or the history. On the marked tasks search is further from the ceiling:

| Public tasks, fully solved | Tasks | Code only | Search | Facts handed over |
|---|---|---|---|---|
| Marked as needing documents | 63 | 33% | 71% | 87% |
| Not marked | 56 | 54% | 87% | 88% |

On the marked tasks search is 15 points behind (7 to 23). By share of requirements it is just above the threshold there, but the interval crosses it.

Both breakdowns were made after the results. A model set the `needs_docs` mark and picked the requirements to leave out. Treat them as a signal, not as proof. [Table 14](docs/tables.md) has the numbers.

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

## Related research

The numbers below come from the sources themselves. Models, data and measures differ, so do not compare them with ours directly.

**Where it agrees**

| Study | What it found | What we saw |
|---|---|---|
| [ContextBench](https://arxiv.org/abs/2602.05892), 1,136 tasks from 66 repositories | Complex tooling does not necessarily find better context than simple commands. Agents often open the right code and then do not use it | The graph gave no clear gain. "Read but not applied" was the most common cause of failure |
| [Embeddings vs. Grep](https://arxiv.org/abs/2611.20455) | For an agent, changing the search tool changes little (96 tasks), changing the model changes a lot (30 tasks) | The graph, the only tool we added to search on a large project, changed little. We did not compare models |
| [Vercel](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals), a company blog | 53% without documentation, 100% with an index of it in `AGENTS.md` | One line about the documentation raised rule-following from 62% to 97% |

**Where it disagrees, or the question is open**

- **[BM25 Wins at Scale](https://arxiv.org/abs/2607.26497).** A keyword index catches up with an agent that searches files at about 10M tokens, and then leads: 50.5 against 30.7 at 600M. The search tool matters there: at full size, on 150 of the 500 questions, the same agent went from 36.9 to 69.4 when it got BM25 instead of file search. The paper asks questions about a company's documents and uses Qwen3.6-27B; we test changes in real projects with Sonnet. We did not run an index on work tasks. So we showed that plain search is close to enough, not that it beats an index.
- **[Deep Agentic Search](https://arxiv.org/abs/2608.01507), 720 questions about code.** Semantic search answered 65% correctly, agentic search 46%. The models are different, and 42% of the agentic failures came from handing work over between agents.
- **[GraphRAG-Bench](https://arxiv.org/abs/2506.05690).** Graphs help when several facts have to be connected: 53.4 against 42.9 for ordinary RAG on novels. On single facts they give little or nothing. The paper does not compare them with an agent that uses grep.
- **[MOOSEDev](https://arxiv.org/abs/2608.13662).** A graph scored 0.98–1.00 on "list everything", "what is missing" and "what replaced this", plain files 0.00–0.12. The author tests their own product. We had no separate tasks of the first two kinds.

## How to check this

| To do this | Look here |
|---|---|
| Recompute the numbers | `python verify.py`, output in [docs/tables.md](docs/tables.md) |
| Understand the test design | [docs/method.md](docs/method.md) |
| Find the weak spots | [docs/limits.md](docs/limits.md) |
| Read a task and an answer, repeat a run | [docs/check.md](docs/check.md) |
| See what comes from others and under which terms | [NOTICE.md](NOTICE.md) |

The most useful things to check are the **requirements in the tasks** and the **judge's verdicts**. A model made those decisions, and the tables would not show a mistake there.

## What still needs testing

In order of importance:

1. **A BM25 index against grep, on PostHog tasks that need documents.** This is the main gap: other research says an index wins on large bases. 30 tasks with two runs cost about $40 per setup at list prices, without the judge.
2. **Search without the line in `CLAUDE.md`.** It would separate the effect of the documents from the effect of the instruction.
3. **The graph on cross-team tasks.** The only hint of a benefit is there, and it rests on 9 tasks.
4. **A blind human rating of 20 answers.** So far only a model has judged the answers and checked the judge.

## Licence

[MIT](LICENSE) for our code, texts and results. Material from other projects keeps its own licence: [NOTICE.md](NOTICE.md).
