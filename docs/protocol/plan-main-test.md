> Translated from the Russian original, [plan-main-test.ru.md](plan-main-test.ru.md). Details of the closed project and part of the explanations about the choice of data were removed. The rules of the test were not changed.

# Research plan: when are grep or a wiki enough, and when is a graph needed

24 December 2026. Draft, waiting for approval.

## Goal

Answer one question: **which persistent knowledge system should an agent get in each of three setups?** The answer is the simplest one that is enough.

We do not compare all systems with each other. In each setup we start with grep and add complexity only if it does not cope.

## Order in each setup

1. **Check the tasks themselves.** Without documentation the agent should often fail; with the facts given in the request it should cope. Otherwise the task says nothing about the knowledge system.
2. **Run grep.** If it is enough, the setup is closed and we build nothing else.
3. **If it is not enough, examine every miss** and take the remedy for the main cause.

| Why it missed | What we try |
|---|---|
| Did not look | A line in `CLAUDE.md`, the main rules always in view |
| Looked but did not find it among many files | Index search |
| Found something outdated or contradictory | Wiki |
| Found one place, missed the related ones | Wiki, then graph |
| Found everything but did it wrong | The knowledge system is not the problem |

4. **Test a new remedy on fresh tasks** of the same kind, with grep next to it again. Otherwise we would fit the solution to misses we already know.

**"Enough"** means: the agent got at least 90% of the result with ready facts. We take 60 tasks per setup. If the 90% interval crosses the border, we add tasks instead of deciding by eye.

## What is already known

| Source | Result |
|---|---|
| Our tests, up to 0.75M tokens of documentation | grep, search and graph are almost equal. Wiki with access to sources: 93.3% against 97.5% for grep on company documents, 33 of 36 against 34 on the game |
| [BM25 Wins at Scale](https://arxiv.org/abs/2607.26497), model Qwen3.6-27B | An agent with files leads on small bases. At about **10M tokens** keyword search catches up and then leads. Four graphs are below both at every size at which they could be built |
| [Direct Corpus Interaction](https://arxiv.org/abs/2605.05242), Claude Code with grep | From 100 to 200 thousand documents: calls 39 → 87, accuracy −13.6 points. At 400 thousand accuracy is 37.5% |
| [HANDBOOK.md](https://arxiv.org/abs/2607.25398) | In long work agents lose details of rules. The best model strictly passed 36% of the tasks |

**Hypothesis:** the next step after grep is not a graph but ordinary search. A graph can win only on "what else will this affect" questions, where several links have to be followed.

**Weak point of the hypothesis:** both studies of scale measured finding answers, not development, and one of them used a weak model. Our tests hardly checked links either, and those are the graph's strong side.

## What we vary in the tests

The boundary depends on more than the number of documents. If grep copes, we make one of the conditions harder:

| Condition | Values |
|---|---|
| Size of the base | 0.75 → 7 → 60 → 600M tokens |
| Kind of task | one place / many places / a chain of links |
| State of the base | tidy / with outdated and contradictory records |
| How full the session is | empty / 30% of the window / right after compaction |
| Limits of the base | one repository / the whole company at once |

## Three setups and data

### A. Small project
- **The author's personal project** (closed, details removed). Real decisions and cancellations. We work in a copy.
- **Space Station 14**: code and 331 documents, already prepared.

### B. A team with an SDK and services
**[PostHog](https://github.com/PostHog/posthog)**: an open company that makes telemetry SDKs and services.
- more than 50 thousand code files, more than 80 products and dozens of services, 81 thousand accepted changes;
- [website](https://github.com/PostHog/posthog.com): about 4,300 documents, 27 MB, roughly 7M tokens. Of these, 415 are about company processes, 137 are team pages; also marketing, blog, SDK documentation.

We take two sizes: **a slice of one team** (the SDK, its services and pages) and **the whole company**. This directly checks the guess that it is better to keep a separate base for each area.

### C. A large game (AAA)
**I found no open internal documents of an AAA studio, not even estimates of their volume.** So we build a substitute from two real parts:
- **[Cataclysm: DDA](https://github.com/CleverRaven/Cataclysm-DDA)**: 10.5 thousand files, 6.9 thousand of them with game data (items, recipes, monsters), and 50 thousand accepted changes. The change template has the fields "why" and "which alternatives were rejected". This is a real history of balance decisions.
- **EnterpriseRAG-Bench** (512 thousand documents, 2.5 GB, already on disk): a layer of large-company documents around the game. It is artificial and not about games.

We do not take Unreal Engine: its sources are not open. The test does not cover 3D models, only texts about them.

## Tasks: as in real work

No "what is this person's name" questions. Every task starts with an ordinary request:

| Kind | Example | Do links matter |
|---|---|---|
| **Change the balance** | "Blacksmith armour is too easy to make. Make it harder and tell me what else it affects" | yes |
| **Change something shared** | "We are changing the telemetry event format. Which SDKs, services, pages and data retention rules need an update?" | yes |
| **Repeat an old idea** | Asks for something already tried and rolled back. The agent should warn | a little |
| **Build a feature by the rules** | Code where the rule is written only in the documentation | no |
| **A page for marketing** | Feature landing page: facts, prices and style must match the documentation | a little |
| **Find out why** | "Why is this done so strangely, can we simplify it?" | yes |

**Where the right answer comes from.** Not from a model's head but from the project's history:
- we take a real accepted change and give the agent the project **before** it;
- we look at which places the authors touched;
- we add places the authors forgot and fixed later;
- a separate reviewer removes files the request does not need, and also looks for other correct solutions.

We take changes of the last months and check that the model does not know the answer without the project. The agent does not get the branch with future changes.

**Before the large run you look at 10 tasks** in Russian, as HTML, and say whether this resembles real work. We throw out those that do not.

## Long sessions

First the agent does other work in the same project: reads files, edits code, makes mistakes. When about 30% of the window is filled, it gets the task. Three states: empty session, 30%, right after compaction.

Not random text but real leftovers of work: the agent cannot tell them from the job so easily.

## What we measure

1. How many of the needed places were found and how many were named wrongly.
2. Whether rules and earlier decisions were followed.
3. Price and time of a task.
4. Price of building **and updating** the base after 50 real changes.
5. Confident wrong answers, separately from "did not find".

We freeze the rule, the tasks and the checks before the first run.

## Stages

| | What we do | When we stop |
|---|---|---|
| **1. Data** | Project snapshots, check whether there are enough real changes | Fewer than 60 tasks: switch to another project |
| **2. Trial tasks** | 10 tasks, you look at them | Not like real work: redo |
| **3. Setup A** | SS14 is already done in an empty session. Left: long sessions and the disorder in the author's personal project | grep is enough: closed |
| **4. Setup B** | grep on one team's slice, then on the whole company | grep is enough: closed |
| **5. Setup C** | grep on the large base | grep is enough: closed |
| **6. Conclusion** | Table: setup, what to take, what broke the previous option | |

All runs use Sonnet on a subscription. Opus repeats only disputed places. I name the number of runs before each stage.

## Building sets a limit by itself

Scaled from our SS14 wiki (2.9 MB, 94 minutes, $25 at list prices), if growth is linear:

| Base | Building the wiki | Time if built sequentially |
|---|---|---|
| PostHog website, 27 MB | about $235 | about 15 hours |
| 2.5 GB | about $21,000 | about 8 weeks |

The graph on company documents cost $34 for 3 MB, so the order of magnitude is the same. That is why we do not build a full wiki or graph at the largest size: there we test "a small base for one's own area plus search over the rest".

## What the research will not show

- How this works in a real AAA studio. Setup C tests size and links, but not a studio's ways of working.
- How a base lives for a year. We check only 50 changes.
- The boundary will hold for Claude and these projects, to an order of magnitude: "about 10M tokens", not an exact number.
