"""Ask every question through every arm, resumably."""
import random
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict

from race.arms import Arm
from race.claude_call import CallFailed, CallResult, call_claude
from race.jsonl_log import JsonlLog
from race.question import Question

MODEL = "sonnet"
TIMEOUT = 300
MAX_TRIES = 3


def ask(arm: Arm, question: Question) -> CallResult:
    return call_claude(arm.make_prompt(question), model=MODEL, cwd=arm.cwd, tools=arm.tools,
                       system_append=arm.system_append, mcp_config=arm.mcp_config, timeout=TIMEOUT)


def run(questions: list[Question], arms: list[Arm], log: JsonlLog, *, seed: int, workers: int = 4,
        call: Callable[[Arm, Question], CallResult] = ask) -> list[tuple[str, str]]:
    """Returns (question id, arm) pairs that never got a valid run. CallFailed stops everything."""
    rows = log.rows()
    valid = {(r["question"], r["arm"]) for r in rows if r["valid"]}
    tries = Counter((r["question"], r["arm"]) for r in rows)
    pairs = [(q, a) for q in questions for a in arms if (q.id, a.name) not in valid]
    random.Random(seed).shuffle(pairs)

    def work(question: Question, arm: Arm) -> tuple[str, str] | None:
        for _ in range(MAX_TRIES - tries[question.id, arm.name]):
            result = call(arm, question)
            broken = [e for e in result.tool_errors if e["name"].endswith(("__search_documents", "__graph__search"))]
            if broken:
                raise CallFailed(f"{arm.name}: search is broken: {broken[0]['error']}")
            ok = not result.outside_paths
            log.append({"question": question.id, "arm": arm.name, "valid": ok, **asdict(result)})
            if ok:
                return None
        return question.id, arm.name

    pool = ThreadPoolExecutor(workers)
    try:
        futures = [pool.submit(work, q, a) for q, a in pairs]
        return [f.result() for f in as_completed(futures) if f.result()]
    finally:
        pool.shutdown(cancel_futures=True)
