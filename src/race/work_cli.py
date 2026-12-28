"""Command line for the working-agent test: python -m race.work_cli <command>."""
import argparse
import json
import queue
import random
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from race.arms import PROMPTS, _skill_body
from race.claude_call import call_claude
from race.game_cli import PLUGIN
from race.jsonl_log import JsonlLog
from race.judge import ask_json, ask_judge, fill, numbered
from race.work_tasks import WorkTask, load_work_tasks, prompt_for, run_check
from race.workspace import Workspace

HOME = Path("data/ss14/work")
DOCS = Path("data/ss14/base")
TOOLS = ["Read", "Grep", "Glob", "Edit", "Write"]
SEED = 20261224
TIMEOUT = 900
WIKI = Path("data/ss14/wiki")
PARTS = {"none": "a", "fact": "a", "grep": "b", "silent": "b", "wiki": "w"}  # which copy an arm works in; "silent": docs nobody mentions


def _system(arm: str) -> str:
    text = (PROMPTS / "work_all.txt").read_text(encoding="utf-8")
    if arm in ("grep", "wiki"):
        text += (PROMPTS / "work_docs.txt").read_text(encoding="utf-8")
    if arm == "wiki":
        text += (PROMPTS / "work_wiki.txt").read_text(encoding="utf-8").replace(
            "{skill}", _skill_body(PLUGIN / "skills/query/SKILL.md"))
    return text


def ask(tasks: list[WorkTask], arms: list[str], repeats: int, code: Path, slots: Path, model: str, workers: int,
        log: JsonlLog) -> None:
    done = {(r["task"], r["arm"], r["repeat"]) for r in log.rows() if not r["timed_out"]}
    jobs = [(t, a, n) for n in range(repeats) for t in tasks for a in arms if (t.id, a, n) not in done]
    random.Random(SEED).shuffle(jobs)
    knowledge = {"a": {}, "b": {"docs": DOCS}, "w": {"docs": WIKI}}
    pools: dict[str, queue.Queue] = {PARTS[a]: queue.Queue() for a in arms}
    for kind, pool in pools.items():
        for number in range(workers):
            root = slots / f"{kind}{number}"
            pool.put(Workspace(root) if root.exists() else
                     Workspace.create(root, {"": code, **knowledge[kind]}))

    def one(job: tuple[WorkTask, str, int]) -> None:
        task, arm, repeat = job
        pool = pools[PARTS[arm]]
        space = pool.get()
        try:
            space.reset()
            result = call_claude(prompt_for(task, arm), model=model, cwd=space.root, tools=TOOLS,
                                 system_append=_system(arm), timeout=TIMEOUT)
            changed, added = space.changes()
            log.append({"task": task.id, "arm": arm, "repeat": repeat, "model": model, "changed": changed,
                        "added": added, **asdict(result)})
        finally:
            pool.put(space)

    with ThreadPoolExecutor(workers) as executor:
        list(executor.map(one, jobs))


def judge_text(task: WorkTask, added: dict[str, str], answer: str) -> dict[str, bool]:
    text = "\n\n".join(f"### File {name}\n{body}" for name, body in added.items()) + f"\n\n### Final message\n{answer}"
    statements = ["The answer contains the text or file that this request asked for: " + task.request, *task.rubric]
    marks = ask_json(fill("judge_facts.txt", answer=text, statements=numbered(statements)),
                     lambda v: isinstance(v, list) and len(v) == len(statements) and set(v) <= {"yes", "no"}, ask_judge)
    names = ["done", *(f"rubric_{n}" for n in range(1, len(task.rubric) + 1))]
    return {name: mark == "yes" for name, mark in zip(names, marks, strict=True)}


def score(tasks: list[WorkTask], runs: JsonlLog, log: JsonlLog) -> None:
    known, done = {t.id: t for t in tasks}, {(s["task"], s["arm"], s["repeat"]) for s in log.rows()}

    def one(row: dict) -> None:
        task = known[row["task"]]
        marks = run_check(task, row["changed"], row["added"], row["text"]) if task.script else \
            judge_text(task, row["added"], row["text"])
        log.append({"task": task.id, "arm": row["arm"], "repeat": row["repeat"], "marks": marks})

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, [r for r in runs.rows() if not r["timed_out"] and r["task"] in known
                            and (r["task"], r["arm"], r["repeat"]) not in done]))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["ask", "score"])
    parser.add_argument("name", help="name of the run, e.g. pilot")
    parser.add_argument("--code", type=Path)
    parser.add_argument("--slots", type=Path, help="folder outside the project for the throwaway copies")
    parser.add_argument("--arms", nargs="+", choices=list(PARTS), default=["none", "fact", "grep"])
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--model", default="sonnet")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    kept = json.loads((HOME / "kept.json").read_text())
    tasks = [t for t in load_work_tasks(HOME) if t.id in kept]
    runs = JsonlLog(HOME / f"{args.name}.jsonl")
    if args.command == "ask":
        start = time.monotonic()
        ask(tasks, args.arms, args.repeats, args.code, args.slots, args.model, args.workers, runs)
        print(f"{time.monotonic() - start:.0f}s")
    else:
        score(tasks, runs, JsonlLog(HOME / f"{args.name}_scores.jsonl"))


if __name__ == "__main__":
    main()
