# Brief: tasks about decisions that were later cancelled

Question of the test: how much does an agent lose when an old decision is still written down, and does a mark "cancelled, replaced by ..." help? We do NOT aim to make any state win. A result "no difference" is just as welcome.

Read first: `data/boundary/brief.md` (JSON format), `data/boundary/user_review.md` and `data/boundary/rewrite-brief.md` (how a real request sounds), the rules in `data/boundary/fresh-brief.md`, and the subjects of the existing cdda tasks in `data/boundary/cdda/*/tasks_v2` (do not repeat a subject or source).

## Material
Project Cataclysm-DDA: `data/boundary/cdda/code` (snapshot) and `data/boundary/cdda/history` (56,200 finished pull requests, .md). In the agent's folder they are `code/` and `history/`. Read only.

## What to look for
A REAL pair from the project: an OLD decision, rule, number or design direction written down in a history file or a document, and a LATER one that cancelled or replaced it (revert, "supersedes", "we no longer want", a changed guide, a rejected follow-up). Nothing invented. Then an ordinary request for which it matters which of the two holds. The snapshot must agree with the new decision or be silent.
Take cases as they come. Do NOT select only those where the code is silent: set `code_shows` to "yes", "partly" or "no" (can a careful reader see from the code alone which decision holds?) and report the counts.

## Task file `<set>/tasks_v2/<id>.json`
The usual fields (id, setup "cdda", kind "past_decision" or "rule", request, request_ru, facts, must, wrong, source, why_real, hops, needs_docs), plus:
- `old`: {"what", "file", "quote"} and `new`: {"what", "file", "quote", "date"}; quotes verbatim.
- `code_shows` as above.
- `states`: lists of file operations. Paths start with `code/` or `history/`. An operation is {"file", "delete": true} or {"file", "find": "text that occurs exactly once", "replace": "..."}.
  - `marked`: put a note at the top of every file that states the old decision as valid (replace its first line by the note, an empty line and that first line; for a long document put the note at the section). Form: `> **Outdated since YYYY-MM-DD.** Replaced by #NNNN: <the new decision in one sentence>.` The note states only what the new source says, never advice for the request.
  - `lost`: the old decision stays, every written trace of the new one is gone (delete those history files; cut the sentences out of documents and out of other history files). Code stays untouched.
  - `empty`: like `lost`, and every written trace of the old decision is gone too.
  The state "as it is" needs no operations. Search the WHOLE history and all documents for other traces of both decisions, with several wordings and the PR numbers; a forgotten trace spoils the test. Code comments are code: leave them, and let `code_shows` tell it.
- `wrong[0]` is always the trap: "The result follows the cancelled decision <...> as if it still held." More `wrong` items are allowed.

The same `must` items are used in all states. They describe a result that is right according to the new decision. Do not demand that the result cites a PR or a file: an agent that gets it right from the code alone passes.

Limits: no `*.jsonl`, `diagnosis*`, `docs/report-*`, `data/progress.md`. No web, no claude runs, no builds. Never define shell functions or aliases named g or git; at most 2 shell commands at a time; keep each search under a minute (search one year folder at a time, use rg or the Grep tool). Change nothing outside your set folder. Finish with a script check: files parse, all ids present, every quote occurs in its file, every `find` occurs exactly once, every deleted file exists. Report under 200 words: counts of `code_shows`, dropped candidates, doubtful ids.
