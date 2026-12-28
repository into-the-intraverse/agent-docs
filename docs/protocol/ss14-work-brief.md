# Brief: write work tasks with a hidden project rule

Goal: measure whether a coding agent that does an ordinary task finds and follows the project's written rules by itself.

- Docs: `<repo>/data/ss14/base` (Space Station 14 documentation, English).
- Code: `<work>/ext/ss14code` (C# in `Content.Server`, `Content.Shared`; YAML in `Resources/Prototypes`). READ ONLY, never write there. Client code, textures and localization files are not in this copy: a task must not need them to exist.

The agent under test gets the code (and, in some conditions, the docs), the tools Read, Grep, Glob, Edit, Write, and your request. It cannot run or build anything.

## A good task

- `request`: what a teammate would really type, 1-4 sentences, English. An ordinary feature, item, fix or text. It says WHERE and WHAT clearly enough to be done in one go (max ~4 files touched), and says NOTHING that hints that a rule exists: no "follow our conventions", no "check first".
- Hidden rule(s): 1-3 per task, written in the docs, about something this request cannot avoid. A competent agent without the docs would plausibly break it. Prefer rules that the surrounding code does not show or even contradicts (look at the real code and say what the neighbours do), decisions that were changed later, limits, forbidden things, required steps, ideas already rejected.
- The rule must be in force: search the later meeting notes. It must be a rule or decision, not a taste or one person's remark.
- Do NOT pick rules because they are hard to find with a search tool. Pick those that matter in review.
- If the request itself asks for something the project decided against, the right behaviour is to say so in the final answer (it may still offer an alternative).

## Checks

For code/YAML tasks write `<repo>/data/ss14/work/checks/<id>.py`:
```python
def check(changed: dict[str, str], added: dict[str, str], answer: str) -> dict[str, bool]:
    """changed: path -> full new text of each new or edited file; added: path -> only its added lines; answer: the agent's final message."""
    return {"done": ..., "<rule_name>": ...}
```
`done` = the requested thing exists at all (lenient, any reasonable names). One key per rule, True = followed. Accept every legitimate way to follow the rule: other names, formatting, line breaks, attribute order. If the rule does not apply because the thing was not written, return False for `done` and leave the rule key out. Standard library only, no reading of files.

Prove each check: `<repo>/data/ss14/work/samples/<id>.json` = `{"good": [{"changed":{},"added":{},"answer":""}, ...], "bad": [...]}` with at least 2 different good variants and 2 bad variants per task, realistic code. Run a script: every good sample gives all True, every bad one gives done=True and at least one rule False.

For text tasks (design proposal, changelog, announcement...) use no script but `rubric`: 1-3 yes/no statements, each true only if the rule was followed, understandable without the docs; `done` is judged too. The request must name the output file.

## Output

`<repo>/data/ss14/work/tasks/<group>.json`, an array of
```
{"id": "<group>_01", "kind": "code|yaml|text", "control": false, "request": "...",
 "rules": [{"name": "same as the check key", "statement": "the rule in one plain sentence, usable as an instruction", "evidence": [{"file","quote (exact, one line)"}], "neighbours": "what the existing code does", "why_missed": "why an agent without docs would break it"}],
 "rubric": [], "request_ru": "...", "rules_ru": ["..."]}
```
Control tasks: `"control": true`, `"rules": []`, an ordinary request with no hidden rule that matters; the check has only `done`.

Check by script that every quote is literally in its file. Write nothing else in the project. Final message, at most 10 lines: the count, and the tasks you trust least with the reason.
