# Brief: make the task requests sound like the real owner

The owner reviewed 10 sample tasks and called 7 unrealistic. The verdicts and the owner's own wording are in `data/boundary/user_review.md` (Russian). Compare them with the originals (`<set>/tasks/<id>.json`, fields `request`, `request_ru`).

What the owner changed: a real request states the problem or the wish and stops. It does not dictate the solution ("remove it", "raise the limit"), does not say how the result should look, and does not hint at what to check. It is short and casual, sometimes unsure, sometimes just "why?". A clear wish is still fine when a real person would have it (ph_team_17, pl_05).

## Your job, for every task of your set
1. Read the task JSON. Never change anything in `<set>/tasks/`. Write the new version to `<set>/tasks_v2/<id>.json`, same id and same fields, valid JSON.
2. Rewrite `request` (English) and `request_ru` (Russian, same meaning) in the owner's manner. For the 7 ids with the owner's wording use that wording, `request` being a faithful English translation. The ids answered "да" (pl_05, cd_eng_14, ph_team_10) keep their request word for word. If another request already fits, keep it and set `"request_changed": false`; otherwise `true`.
3. The request must still be a doable piece of work that leads to the same knowledge. It must not become a riddle: a colleague on that project would understand what is wanted. Do not add hints about documents, history or side effects.
4. Re-check `must` and `wrong` against the NEW request. The rubric must be fair to every sensible answer:
   - If the request now leaves the solution open, an item that only fits one solution must be reworded conditionally ("if the helmet is removed, ...") or replaced by what any good solution must respect. A conditional item counts as met when its condition does not apply; write that in the item.
   - If the request only asks why or how, do not demand a code change; demand the right cause and what follows from it.
   - Keep the items that test the hidden knowledge (old decision, rule, affected place). Do not make the rubric easier or harder than the new request justifies.
   - Every item keeps `evidence` and an exact `quote`; open the file in the snapshot and check any you change or add.
5. Keep `facts` true and complete for the new request: `facts` is given to one group of agents as the full knowledge needed, without telling them the wanted answer.
6. Add `"v2_note"`: one sentence on what you changed and why.
7. If a task cannot be made realistic, still write the file, with `"drop": true` and the reason in `v2_note`.

## Limits
- Do not open any `*.jsonl`, `diagnosis.json`, `docs/report-*` or `data/progress.md`: they hold results, and you must not know them.
- Snapshots and histories are read only. Do not run claude, builds or tests. No web requests.
- Do not define shell functions or aliases named g or git. At most 3 shell commands at a time; other work is running on this machine.
- At the end check with a script that all files parse, ids are complete, and each quote of a changed item occurs in its file. Report in under 200 words: number changed, kept, dropped, and doubtful ids.
