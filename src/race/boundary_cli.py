"""Boundary research: python -m race.boundary_cli slots|ask|score <setup>."""
import argparse
import queue
import random
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from race.arms import GRAPH_TOOLS, PROMPTS
from race.boundary_base import create_slot
from race.boundary_states import STATES, apply_state, load_states, to_snapshot
from race.boundary_tasks import HOME, BoundaryTask, load_tasks, prompt_for, score
from race.claude_call import CallFailed, CallResult, call_claude
from race.jsonl_log import JsonlLog
from race.judge import ask_json, ask_judge, fill, numbered
from race.workspace import Workspace

SLOTS = HOME / "slots"
TOOLS = ["Read", "Grep", "Glob", "Edit", "Write"]
SEED = 20261225
TIMEOUT = 1800


VARIANT = {"none": "code", "nowiki": "nowiki", "slice": "slice"}  # any other arm works in the full folder


def make_slots(setup: str, variant: str, count: int) -> None:
    def one(number: int) -> None:
        root = (SLOTS / f"{setup}-{variant}-{number}").resolve()
        if not root.exists():
            create_slot(setup, root, variant)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(one, range(count)))


def work(task: BoundaryTask, arm: str, space: Workspace, model: str, system: str) -> CallResult:
    """`rules`: extra lines in CLAUDE.md; `graph`: also the graph tools; `check`: a second step in the same session; other arms: one plain call."""
    graph = arm == "graph"

    def call(prompt: str, session: list[str] | None = None) -> CallResult:
        return call_claude(prompt, model=model, cwd=space.root, tools=[*TOOLS, *(GRAPH_TOOLS if graph else [])],
                           mcp_config=HOME / "posthog/graph_db/mcp.json" if graph else None, system_append=system,
                           timeout=TIMEOUT, sources="project", session=session)

    if arm in ("rules", "graph"):
        file, extra = space.root / "CLAUDE.md", (PROMPTS / f"boundary_{arm}.txt").read_text(encoding="utf-8")
        file.write_text(file.read_text(encoding="utf-8") + extra, encoding="utf-8", newline="\n")
        result = call(prompt_for(task, arm))
        file.write_text(file.read_text(encoding="utf-8").replace(extra, ""), encoding="utf-8", newline="\n")
        return result
    if arm == "check":
        name = str(uuid.uuid4())
        first = call(prompt_for(task, arm), ["--session-id", name])
        if first.timed_out:
            return first
        return joined(first, call((PROMPTS / "boundary_check.txt").read_text(encoding="utf-8"), ["--resume", name]))
    return call(prompt_for(task, arm))


def joined(first: CallResult, second: CallResult) -> CallResult:
    """Both steps as one run. The price of a resumed session already contains the first step."""
    both = {f: getattr(first, f) + getattr(second, f) for f in (
        "seconds", "turns", "tokens_in", "tokens_cache_write", "tokens_cache_read", "tokens_out",
        "tool_calls", "outside_paths", "tool_errors")}
    return replace(second, context_peak=max(first.context_peak, second.context_peak), **both)


def ask(setup: str, tasks: list[BoundaryTask], arms: list[str], repeats: int, model: str, log: JsonlLog) -> None:
    done = {(r["task"], r["arm"], r["repeat"]) for r in log.rows() if not r["timed_out"]}
    jobs = [(t, a, n) for n in range(repeats) for t in tasks for a in arms if (t.id, a, n) not in done]
    random.Random(SEED).shuffle(jobs)
    pools = {}
    for variant in {VARIANT.get(arm, "full") for arm in arms}:
        pools[variant] = queue.Queue()
        for path in sorted(SLOTS.glob(f"{setup}-{variant}-*")):
            pools[variant].put(Workspace(path.resolve()))
    system = (PROMPTS / "boundary_all.txt").read_text(encoding="utf-8")
    states = load_states(setup) if set(arms) & set(STATES) else {}

    def one(job: tuple[BoundaryTask, str, int]) -> None:
        task, arm, repeat = job
        pool = pools[VARIANT.get(arm, "full")]
        space = pool.get()
        try:
            to_snapshot(space)
            if arm in STATES:
                apply_state(space, states[task.id][arm])
            result = work(task, arm, space, model, system)
            log.append({"task": task.id, "arm": arm, "repeat": repeat, "model": model, "diff": space.diff(),
                        **asdict(result)})
        except CallFailed as error:
            print(task.id, arm, repeat, str(error)[:200], flush=True)
        finally:
            pool.put(space)

    with ThreadPoolExecutor(sum(p.qsize() for p in pools.values())) as executor:
        list(executor.map(one, jobs))


def judge(task: BoundaryTask, row: dict, prompt: str = "boundary_judge.txt") -> dict:
    statements = [*task.must, *task.wrong]
    allowed = {"yes", "no"} if prompt == "boundary_judge.txt" else {"yes", "no", "na"}
    marks = ask_json(
        fill(prompt, request=task.request, diff=row["diff"] or "(no files changed)", answer=row["text"],
             statements=numbered(statements)),
        lambda v: isinstance(v, list) and len(v) == len(statements) and set(v) <= allowed, ask_judge)
    must = [None if m == "na" else m == "yes" for m in marks[:len(task.must)]]
    wrong = [m == "yes" for m in marks[len(task.must):]]
    return {"must": must, "wrong": wrong, **score(must, wrong)}


def score_all(tasks: list[BoundaryTask], runs: JsonlLog, log: JsonlLog, prompt: str = "boundary_judge.txt") -> None:
    known, done = {t.id: t for t in tasks}, {(s["task"], s["arm"], s["repeat"]) for s in log.rows()}
    rows = [r for r in runs.rows() if not r["timed_out"] and r["task"] in known
            and (r["task"], r["arm"], r["repeat"]) not in done]

    def one(row: dict) -> bool:
        """One failed judge call must not stop the others; the next start scores the missing rows."""
        key = {k: row[k] for k in ("task", "arm", "repeat")}
        try:
            log.append({**key, **judge(known[row["task"]], row, prompt)})
        except Exception as error:
            print(f"NOT SCORED {key}: {error}", flush=True)
            return False
        return True

    with ThreadPoolExecutor(6) as pool:
        missing = list(pool.map(one, rows)).count(False)
    if missing:
        raise SystemExit(f"{missing} of {len(rows)} not scored")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["slots", "ask", "score"])
    parser.add_argument("setup")
    parser.add_argument("--name", default="main")
    parser.add_argument("--arms", nargs="+", default=["none", "fact", "grep"])
    parser.add_argument("--ids", nargs="+")
    parser.add_argument("--tasks", default="tasks", help="task folder: tasks or tasks_v2")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--model", default="sonnet")
    parser.add_argument("--variant", choices=["full", "code", "nowiki", "slice"], default="full")
    parser.add_argument("--count", type=int, default=4)
    args = parser.parse_args()
    if args.tasks != "tasks" and args.name == "main":
        parser.error("give another --name for another task folder")
    start = time.monotonic()
    if args.command == "slots":
        make_slots(args.setup, args.variant, args.count)
    else:
        tasks = [t for t in load_tasks(args.setup, folder=args.tasks) if not args.ids or t.id in args.ids]
        runs = JsonlLog(HOME / args.setup / f"{args.name}.jsonl")
        if args.command == "ask":
            ask(args.setup, tasks, args.arms, args.repeats, args.model, runs)
        else:
            score_all(tasks, runs, JsonlLog(HOME / args.setup / f"{args.name}_scores.jsonl"),
                      "boundary_judge.txt" if args.tasks == "tasks" else "boundary_judge_v2.txt")
    print(f"{time.monotonic() - start:.0f}s")


if __name__ == "__main__":
    main()
