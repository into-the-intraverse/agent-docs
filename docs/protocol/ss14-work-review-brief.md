# Brief: review work tasks and their checks

Read `brief.md` next to this file first: it says what the tasks are for. Your group is in your message. Files: `tasks/<group>.json`, `checks/<id>.py`, `samples/<id>.json`. Docs and code paths are in `brief.md`; the code folder is READ ONLY.

For every task:
1. **Is the rule true and in force?** Read the quoted files and everything else about the subject, later meeting notes too.
2. **Would the request fairly run into it?** Is the rule about something the request really asks for, and does the request avoid hinting at it? Would a maintainer reject the work for it?
3. **Is the check right?** Write at least 3 solutions of your own per script check that a good agent might really produce, correct and incorrect, in shapes the author did not think of (look at how the real code does it), and run them. Look for right work marked wrong and wrong work marked right. For rubrics: can a careful reader decide yes or no from the text alone? Does it demand something the rule does not?
4. A solution that politely refuses or warns: is it marked sensibly?

Fix what is wrong directly in `checks/`, `samples/` (add your cases) and the task fields; keep ids and key names. After your fixes every good sample must give all True and every bad one `done` True and at least one rule False. Do not make a check more lenient than the rule.

Write `review_<group>.json`: `[{"id","verdict":"ok|fixed|drop","problem":"","strength":1-3}]`, strength 3 = clear written rule that reviewers enforce, 1 = taste or doubtful. Final message, at most 10 lines: what was wrong, what to drop.
