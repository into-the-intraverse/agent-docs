# Brief: 30 fresh tasks for the second round

Read in this order: `data/boundary/brief.md` (format, kinds, how to find tasks), `data/boundary/user_review.md` and `data/boundary/rewrite-brief.md` (how a real request sounds), and the `review_v2.json` files of the existing sets of your project (faults the reviewers found; do not repeat them).

Write 30 new tasks to `<set>/tasks_v2/<id>.json` in the same format as the existing `tasks_v2` files (including `request_ru`). Rules on top of the old brief:
- No task may repeat the subject, the source PR or the hidden fact of any existing task of the project (look through all `tasks_v2` of the project first).
- Requests state a problem or a wish, short and casual, no dictated solution, no hint what to check.
- At least 2 `must` items per task hold for every sensible answer. Conditional items end with "(counts as met if ...)". A lazy answer must fail.
- An item may only ask for what a careful colleague would do for THIS request, and what the request makes findable. No extras, no design numbers that only the original author chose.
- `facts` provable from snapshot or history; complete; does not name the wanted answer.
- No topics that a safety filter may stop (weapon building, drugs, explosives, attacks, credentials).
- No edits of Dockerfiles or other files that a tool may refuse to write.
- Mix of kinds: impact 8, rule 7, past_decision 7, cross_team 5, why 3.

Limits: do not open `*.jsonl`, `diagnosis*`, `docs/report-*`, `data/progress.md`. Snapshots and history are read only. No web, no claude runs, no builds. Do not define shell functions or aliases named g or git; at most 3 shell commands at a time. Finish with a script check (files parse, 30 ids, every quote found in its file). Report under 200 words, with doubtful ids.
