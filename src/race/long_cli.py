"""Work tasks asked in a session that is already full: python -m race.long_cli fill|ask."""
import argparse
import json
import queue
import random
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from race.claude_call import CallFailed, call_claude
from race.jsonl_log import JsonlLog
from race.long_session import AREAS, clone, compact, fill
from race.work_cli import HOME, PARTS, SEED, TIMEOUT, TOOLS, _system
from race.work_tasks import load_work_tasks, prompt_for
from race.workspace import Workspace

TARGET = 300_000  # 30% of the window
COPIES = 2


def fill_all(slots: Path, arms: list[str], model: str) -> None:
    """Two different fillers per arm (one per repeat), each in `COPIES` folders."""
    def one(job: tuple[str, int]) -> None:
        arm, repeat = job
        first = slots / f"long-{arm}-{repeat}-0"
        record = slots / f"long-{arm}-{repeat}.json"
        if record.exists():
            return
        Workspace(slots / f"{PARTS[arm]}{repeat}").reset()
        clone(slots / f"{PARTS[arm]}{repeat}", first, [])
        areas = AREAS[:]
        random.Random(SEED + repeat).shuffle(areas)
        done = fill(first, areas, _system(arm), model, TOOLS, TARGET)
        done["compacted"] = compact(first, done["session"], model, TOOLS)
        for copy in range(1, COPIES):
            clone(first, slots / f"long-{arm}-{repeat}-{copy}", [done["session"], done["compacted"]])
        record.write_text(json.dumps(done), encoding="utf-8")
        print(arm, repeat, done["peak"], done["steps"], flush=True)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, [(a, r) for a in arms for r in range(2)]))


def ask(slots: Path, arms: list[str], states: list[str], model: str, only: list[str] | None, log: JsonlLog) -> None:
    kept = json.loads((HOME / "kept.json").read_text())
    tasks = [t for t in load_work_tasks(HOME) if t.id in (only or kept)]
    done = {(r["task"], r["arm"], r["repeat"]) for r in log.rows() if not r["timed_out"]}
    jobs = [(t, a, s, r) for r in range(2) for t in tasks for a in arms for s in states
            if (t.id, f"{a}-{s}", r) not in done]
    random.Random(SEED).shuffle(jobs)
    pools: dict[tuple[str, int], queue.Queue] = {}
    for arm in arms:
        for repeat in range(2):
            pools[arm, repeat] = queue.Queue()
            for copy in range(COPIES):
                pools[arm, repeat].put(Workspace(slots / f"long-{arm}-{repeat}-{copy}"))
    ids = {key: json.loads((slots / f"long-{key[0]}-{key[1]}.json").read_text(encoding="utf-8")) for key in pools}

    def one(job) -> None:
        task, arm, state, repeat = job
        space = pools[arm, repeat].get()
        try:
            space.reset()
            session = ids[arm, repeat]["session" if state == "full" else "compacted"]
            result = call_claude(prompt_for(task, arm), model=model, cwd=space.root, tools=TOOLS,
                                 system_append=_system(arm), timeout=TIMEOUT,
                                 session=["--resume", session, "--fork-session", "--no-session-persistence"])
            changed, added = space.changes()
            log.append({"task": task.id, "arm": f"{arm}-{state}", "repeat": repeat, "model": model,
                        "changed": changed, "added": added, **asdict(result)})
        except CallFailed as error:
            print(task.id, arm, state, repeat, str(error)[:200], flush=True)
        finally:
            pools[arm, repeat].put(space)

    with ThreadPoolExecutor(len(pools) * COPIES) as pool:
        list(pool.map(one, jobs))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["fill", "ask"])
    parser.add_argument("--slots", type=Path, required=True)
    parser.add_argument("--arms", nargs="+", default=["grep", "wiki"])
    parser.add_argument("--states", nargs="+", default=["full", "compacted"])
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--name", default="long")
    parser.add_argument("--model", default="sonnet")
    args = parser.parse_args()
    if args.command == "fill":
        fill_all(args.slots, args.arms, args.model)
    else:
        ask(args.slots, args.arms, args.states, args.model, args.only, JsonlLog(HOME / f"{args.name}.jsonl"))


if __name__ == "__main__":
    main()
