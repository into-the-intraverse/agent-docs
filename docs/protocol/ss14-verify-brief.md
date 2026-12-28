# Brief: check expected answers

Docs: `<repo>/data/ss14/base` (Space Station 14 documentation). Use only these files, no web and no own knowledge. Your category name `<k>` is in your message.

Stage 1, blind. Read ONLY `<repo>/data/ss14/verify/<k>_questions.json`. Answer each question yourself with a thorough search of the whole base, including later meeting notes and other names for the same thing. For lists, go through all plausible files. Write `<repo>/data/ss14/verify/<k>_blind.json`: `[{"id", "answer", "files": [...]}]`. Finish this file before stage 2. Until then do not open `data/ss14/candidates/`.

Stage 2, compare. Read `<repo>/data/ss14/candidates/<k>.json` (question, gold, facts, quotes). For every task open the quoted files and try to refute the gold: wrong, incomplete, overstated (discussion told as decision), contradicted elsewhere, a listed fact not asked by the question, more than one fair reading of the question, a question that gives away its answer, a Russian text (`question_ru`, `gold_ru`) that says something else. Where your blind answer and the gold differ, settle it with the text, not in favour of either side.

Write `<repo>/data/ss14/verify/<k>_verdicts.json`: `[{"id", "verdict": "ok" | "fix" | "drop", "problem": "", "evidence": [{"file","quote"}], "fix": {only the changed fields among question, gold, facts, evidence, question_ru, gold_ru — full new values}}]`. "drop" = the answer stays arguable or nobody would ask it. Use "ok" freely if it is sound; do not polish wording.

Change nothing else in the project. Final message, at most 8 lines: counts of ok / fix / drop and the real errors found.
