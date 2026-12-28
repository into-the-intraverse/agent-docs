# Brief: blind review of the rewritten tasks

Read `data/boundary/user_review.md` (what the owner calls realistic), `data/boundary/rewrite-brief.md` (rules the author followed) and `data/boundary/review-brief.md` (what the first review checked). You did not write these tasks; look for faults, do not be polite.

For every `<set>/tasks_v2/<id>.json`, next to its original in `<set>/tasks/`:
1. Is `request` what this owner would type? Problem or wish, no dictated solution, no hint what to check, short. And still understandable: would a colleague know what is wanted? `request_ru` means the same; the owner's own wordings and the three "да" tasks are kept.
2. Rubric against the NEW request. Think of two or three different sensible answers and mark each against the rubric. A good one must pass completely, a careless one must fail. Items that a good answer would have no reason to mention are unfair. Rubrics where a lazy answer ("nothing to do") passes, e.g. because every item is conditional, are too weak.
3. `facts` true, sufficient, and not telling the wanted answer.
4. Changed quotes occur in the named file.

Fix faults directly in `tasks_v2/<id>.json`, but first copy the author's version to `<set>/before_review_v2/<id>.json`. Set `"drop": true` with the reason in `v2_note` only when no fair version exists. Write `<set>/review_v2.json`: list of {id, verdict: keep|fix|drop, reason}.

Limits: the same as in rewrite-brief.md (no result files, snapshots read only, no claude runs or builds, no web, no shell functions or aliases named g or git, at most 3 shell commands at a time). Finish with a script check: all files parse, all ids present, no empty `must` or `facts`, quotes found. Report under 200 words.
