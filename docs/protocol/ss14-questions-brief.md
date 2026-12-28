# Brief: write test tasks about the documentation of a game

Base: `<repo>/data/ss14/base` (English docs of Space Station 14: game design, proposals, code conventions, engine, server hosting, 86 dated maintainer meeting notes). Everything you use must be in these files. No web, no other folders, no knowledge of your own about the game.

The tasks will be used to compare ways of searching the same docs (grep agent, wiki, knowledge graph, vector search). You write for ONE category, named in your message. Write 14 tasks, best first.

## What a good task is

- **A real work situation.** A programmer, game designer, mapper, server host or project lead asks it before or during work. If nobody would ask it at work, drop it.
- **Worded as a person who does NOT know the docs would.** Describe the thing by what it does or by the situation. Do not copy rare words, file names or meeting dates out of the answer's text. But never obscure on purpose: no riddles, and the question must have one clear reading. A normal well-known name (Discord, Cargo, atmospherics) is fine when a real person would use it.
- **One answer that can be checked.** Not an opinion, not "what do the docs say about X".
- **Do not try to make a particular tool fail.** Do not test grep while writing. Pick what matters at work; the difficulty comes from the category.
- Questions of the 14 must rest on different facts, and be spread over design, code, and process/hosting where the category allows.
- Self-contained: no "in the meeting above", no mention of "the documentation".

## Finding the truth

Before you fix an answer, search the WHOLE base for everything else on the same subject, under other names too, and read the later meeting notes. If a later or different text changes the answer, the answer must take that into account. If the base leaves it undecided, either make that the honest answer ("no final decision was recorded; the last state is ...") or drop the task. Meeting notes often record discussion, not decision: do not turn an opinion of one person into a decision.

## Output

Write `<repo>/data/ss14/candidates/<category>.json`: a JSON array of
```
{"id": "<category>_01",
 "type": "<category>",
 "role": "programmer | designer | mapper | host | lead",
 "question": "English, 1-3 sentences",
 "gold": "English, the full correct answer in 1-4 sentences",
 "facts": ["2-8 atomic statements the answer must contain, each checkable on its own; only what the question really asks for"],
 "evidence": [{"file": "path relative to base, forward slashes", "quote": "exact contiguous text copied from the file, 30-300 characters, within one line"}],
 "searched": "which other names and files you checked, and why nothing there changes the answer",
 "question_ru": "same question in plain Russian",
 "gold_ru": "same answer in plain Russian"}
```
Every fact needs support in at least one quote. For a superseded rule, quote both the old and the new text.

Then run a small script that loads the JSON and checks that every quote is literally in its file, and fix what fails. Write no other file in the project; use your scratch folder for scripts. Do not read `data/ss14/candidates/` files of others.

Final message: at most 10 lines. How many tasks, which ones you trust least and why.
