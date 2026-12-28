# Limitations

## Why graphs or RAG could have won without us seeing it

- **There was one graph.** It was built with our instructions from one team's documents and changes of 2026. We did not test a code graph.
- **The graph did not cover everything.** It contains the sources of 70 of the 116 requirements that rest on documents and history. This was counted separately; `verify.py` does not repeat it.
- **The edges were hardly used.** 17 runs of 120. Other instructions might have given more.
- **Cross-team work is barely tested.** Search is weakest there and the graph shows a hint of benefit. There are only 9 such tasks.
- **RAG was not run on work tasks.** Only on questions about 400 documents, where almost everything is near the ceiling.
- **We built no wiki for the large projects.** Only for the personal project, Space Station 14 and the documents of the fictional company.
- **Nothing larger than PostHog was tested.** That is about 118M tokens, of which only 10M are documentation; the history comes on top and was not measured. In [another study](https://arxiv.org/abs/2607.26497) a keyword index catches up with an agent that searches files at about 10M tokens, and wins beyond that. That study used another model, and questions instead of development work.

## Weak spots of the test

- **The set of tasks was designed, not sampled.** The shares of the kinds were set in advance, and the rules were picked because they are easy to break by copying nearby code. The gap between 40% and 79% depends on this mix. In your work it will differ.
- **Part of that gap is built in.** The code-only setup is asked to edit documents it does not have and to cite a history it cannot see. Without the 36 requirements that cannot be met this way, it solves 52% of the public tasks instead of 42%; search stays at 79%. On tasks where a change affects other places the gap is about half as large: 72% against 85%, instead of 58% against 85%.
- **Records and instruction come together.** We do not know how much of the +39 points comes from the line in `CLAUDE.md`: [more](method.md#what-the-agent-is-told).
- **One family of models did almost everything.** Opus wrote the tasks, reviewed them and judged the results. Nobody would notice a mistake they share.
- **The judge was checked by a model too.** 76 of 80 verdicts matched in the main test, and part of that check was not blind. Its data is not included. In the cancelled-decision test 40 of 40 matched blindly, and that data is here.
- **Some requirements are disputable.** 23 of the 63 runs that were not fully solved come from the test itself. All three disagreements with the judge in Cataclysm: DDA concern `cd_bal_13`. We removed nothing.
- **The code was not run.** We scored the edits and the answer, not a working program.
- **One model acted as the agent.** Another model will give other numbers. The logs record only `sonnet`, and the code names the judge `opus`. In 122 saved sessions the agent is `claude-sonnet-5-6`; for the other runs the version cannot be checked.
- **An Opus advisor was available to the agent.** Claude Code adds this tool by itself, and we noticed only after the tests. In the 122 saved sessions it was never called. We checked other runs by price: for 3,579 of 3,581 it equals the price of the Sonnet tokens exactly ($2 per million input, $4 cache write, $0.1 cache read, $10 output). The two exceptions are `cd_bal_15`, `grep`, first version of the tasks; they are not in the main tables. The long Space Station 14 sessions were not checked by price.
- **The agent could not ask questions.** In real life it would.
- **The breakdowns have few tasks.** With 20–50 tasks per group, a difference of a few points is not visible.
- **There are many comparisons.** We did not correct for their number. A single interval just above zero proves nothing.
- **The model may know the projects.** The changes are recent, but the projects are public.

## What we did not test at all

- **A real AAA game.** Cataclysm: DDA is a large open-source game with its data in text files. It stands in for a big studio's project, but it is not one.
- **Access rights.** The agent could read everything.
- **People who are not programmers.** All tasks are requests to an agent that works in a code repository.
- **Binary assets.** Models, textures, maps and other files that text search cannot read.
- **The cost of keeping the base up to date.** The [plan](protocol/plan-main-test.md) promised to measure it after 50 real changes. We did not do it.

## Cancelled decisions

- One game, 30 tasks.
- The tasks were chosen so that the choice between the old and the new decision matters. +40 points is the effect on such tasks, not an average over all work.
- In 13 tasks the code shows the right decision. Most of the difference comes from the other 17.
- We did not test documents that contradict each other, are incomplete or have no date.

## What went wrong along the way

- Two answers to `cd_bal_07` in the first version have no score: the judge refused because of a safety filter. One run is missing in `cdda/v2`: the agent refused.
- Six runs of `cd_eng_09` were rescored: "not applicable" on a mistake had been counted as a mistake.
- In 11 Cataclysm: DDA runs the agent named a path outside its folder. In 10 of them the path did not exist. In one (`cd_age_15`, `lost`, repeat 1) the agent searched the whole test folder for an ammunition type. It was not looking for the answer, and the task was not solved. We kept the run.
- The computer froze once during preparation, and some folders were rebuilt. No runs are lost in the data.
- Response times were measured under different load. Do not compare seconds.

## What is not in this repository

| Missing | Why |
|---|---|
| Tasks, answers and the name of the personal project | closed; only scores and prices remain |
| Copies of Cataclysm: DDA, PostHog and their history | too large; [check.md](check.md) says how to get them |
| The text of edits inside Edit and Write calls | it is in the `diff` field; for Space Station 14 only in `added` |
| Edits in PostHog's `ee/` folder | its licence is not open; `diff` has a note in their place |
| The EnterpriseRAG-Bench documents | get them from the authors; the ids are in `data/erb/sample.json` |

Local paths are replaced with `<project>`, `<repo>`, `<work>` and `<home>`, and the computer owner's name with `<owner>`. The agent sometimes signed files with it.

The original plans and the human's comments were in Russian. They are translated, with the originals next to them (`*.ru.md`). Task files also carry a Russian version of the request, and the Space Station 14 questions a Russian version of the expected answer. The agent never saw either.
