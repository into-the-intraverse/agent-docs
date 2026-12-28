# Earlier tests

These came before the main test and shaped it. Tables: sections 11 and 12 in [tables.md](tables.md).

## Questions about company documents

Source: [EnterpriseRAG-Bench](https://github.com/onyx-dot-app/EnterpriseRAG-Bench), a fictional company. First 100 documents and 40 questions, then 400 and 120.

| Setup | Correct on 400 documents | Price per question | Preparation |
|---|---|---|---|
| haiku.rag | 98.3% | $0.106 | 4 min |
| grep | 97.5% | $0.072 | none |
| BM25, 10 whole documents | 97.5% | $0.151 | almost none |
| research-graph | 97.5% | $0.075 | 100 min, $34 |
| wiki with access to sources (`wiki_raw`) | 93.3% | $0.070 | about 3 h, $33 |
| wiki without access (`wiki`) | 72.5% | $0.058 | the same |

Wiki: the [atomic-wiki](https://github.com/into-the-intraverse/bazaar) plugin 0.7.1, written by the author of this test.

How to read this:
- **Almost everything is near the ceiling.** This test does not show that graphs or RAG are unnecessary.
- **Rule set in advance:** the wiki is no worse than RAG if the lower bound of the difference is above −10 points. The wiki without sources failed it. The wiki with sources barely passed: −5, bound −9.2. That setup was added after the small test and before the answers of the large one.
- **The graph and the wiki were built with different instructions.** The graph builder was told to keep numbers, names and dates.
- In 3 questions the expected answer or the judge was wrong: `qst_0413`, `qst_0325`, `qst_0238`. The table does not correct for them.
- haiku.rag was run twice on the 40 questions: the first time all 52 searches failed. Those answers were discarded.
- haiku.rag's reranking model is not the one its authors use: we took `Qwen3-Reranker-0.6B`, because theirs did not run on our computer. This may have cost haiku.rag some quality.

## Game documentation

Space Station 14, 331 files. The wiki was built with version 0.7.3 in 94 minutes for $25.

**Questions.** Opus wrote 56 tasks, another Opus solved and corrected them. The model solved 15 without the documents, and those were dropped. Of the rest we took at most 10 per kind, 36 in all. grep answered 34 correctly, the wiki 33.

**Working on code.** 16 ordinary requests where a written rule is easy to break, and 4 without a catch.

| What the agent has | Rules followed |
|---|---|
| Code only | 44% |
| Documentation in `docs/`, not mentioned | 62% |
| The same plus a line: the documentation is in `docs/`, follow it | 97% |
| The rule stated in the request | 94% |
| Wiki plus the same line | 94% |

- The setup without the line was added after the first results. It is a finding, not a tested prediction.
- The check for `design_01` is wrong: it did not credit every correct answer. The numbers are left as they are.
- The rules were picked where they are easy to break. Everyday work has fewer violations.

**Long work.** The agent first did 5–7 other tasks and filled a third of its context window, then got the test task. Results did not get worse, not even after compaction. But the line about the documentation was in the system prompt, which is not compacted. A rule given in conversation might get lost. There were only two such long sessions per setup, and all tasks ran in copies of them. The intervals in the table do not account for that.
