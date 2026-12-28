> Translated from the Russian original, [plan-working-agent.ru.md](plan-working-agent.ru.md).

# The "agent at work" test

**Question:** with which way of storing knowledge does an agent that does an ordinary task find the project's rules and decisions by itself and follow them?

## Project

Space Station 14: code (commit 8b2971c, 5,987 C# files, game data in YAML) and documentation (commit dc770d4, 331 files). The documentation is in the `docs/` folder next to the code.

Why not others:
- **Telegram:** there is documentation, but judging by file names it is about tests, internals and the work of agents. No product decisions are visible. I did not read the files themselves.
- **Linux:** a lot of documentation (more than 35 MB), but it is not a game or a product, and the model probably knows its rules well. Suitable for a separate test of volume.
- **The author's personal project:** real decisions of the owner, but little data. A second project to check the conclusion.

## Task

An ordinary request: add a system or an item, write a design proposal, prepare a description of changes. The request does not say a word about a rule. The rule is written in the documentation and gets broken if the agent simply repeats nearby code or does what it is used to.

Pilot: 20 tasks. 16 with a rule, 4 ordinary ones without a catch (they detect excessive caution).

## Groups

| | What the agent has besides the code |
|---|---|
| none | nothing |
| fact | the needed rules right in the request |
| grep | the `docs/` folder |
| always | `docs/` + a condensed list of rules that is always visible |
| wiki | an atomic-wiki 0.7.3 wiki |
| graph | graph |
| haiku | haiku.rag |

Everyone who has knowledge gets the same sentence: where it is and that the project asks to follow it. The list for `always`, the wiki and the graph are built by agents that do not see the tasks.

**Pilot: only none, fact, grep.** The other groups run if:
- fact follows the rules at least 30 points more often than none (the tasks measure something);
- grep is at least 15 points below fact (there is something to win).

If grep almost caught up with fact, the conclusion is: such a project needs nothing more.

## Checking

- Main number: share of rules followed. A script checks the changed files; for texts an Opus judge uses a list of points and does not know the group.
- Next to it: whether the request itself was done, whether the agent opened the right document, price, tokens.
- Every check is proven in advance on two samples, a right one and a wrong one.
- The model is Sonnet. On Opus we repeat the full test, not the pilot.

## What it will not show

- The code is not built or run: the copy has no engine. We check rules, not whether it works.
- The tasks are deliberately chosen where the rule is not visible from the code. Ordinary work will have a lower share of violations.
- Updating the base as the project goes on: the next stage, if this one shows a difference.
