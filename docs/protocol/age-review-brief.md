# Brief: blind review of the cancelled-decision tasks

Read `data/boundary/age-brief.md`, `data/boundary/user_review.md` and `data/boundary/review-v2-brief.md`. You did not write these tasks; look for faults. No outcome of the test is wanted.

For every task of your set:
1. The pair is real: open both sources; the new one really cancels the old one, and the snapshot does not contradict the new one.
2. The request is ordinary, short, no hint; the choice between old and new matters for it. In the state `marked` the note must state only the new decision with its source, not advice for this request.
3. Rubric: think of two or three sensible answers and mark them. A good one passes completely, a careless one fails. It must be possible to pass without citing a PR. `wrong[0]` describes real harm from the cancelled decision; a result that mentions the old decision but does not follow it must not match.
4. The states: search the whole history and the documents yourself, with other words than the author, for forgotten traces of the new decision (`lost`) and of both (`empty`), and for files stating the old decision without a note (`marked`). Fix the operations. `lost` and `empty` must differ only by the traces of the old decision.
5. `facts` true, sufficient, not telling the wanted answer. `code_shows` honest.
6. No subject that a safety filter may stop.

Fix directly in the task file, after copying the author's version to `<set>/before_review/<id>.json`. `"drop": true` with `drop_reason` only if no fair version exists. Write `<set>/review.json`: list of {id, verdict: keep|fix|drop, reason}. Same limits as in age-brief.md. Finish with its script check, for all three states, on top of an in-memory application of the operations. Report under 200 words.
