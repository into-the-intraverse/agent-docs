"""Numbers for the report."""
import random
from collections import defaultdict
from statistics import mean, median

from race.jsonl_log import JsonlLog

ARMS = ["wiki", "wiki_raw", "graph", "haiku", "bm25", "grep"]


def paired_interval(a: list[bool], b: list[bool], level: float = 0.90, rounds: int = 20000) -> tuple[float, float]:
    """Bootstrap over questions for mean(a) - mean(b)."""
    diffs = [x - y for x, y in zip(a, b, strict=True)]
    rng = random.Random(0)
    means = sorted(mean(rng.choices(diffs, k=len(diffs))) for _ in range(rounds))
    tail = (1 - level) / 2
    return means[int(tail * rounds)], means[int((1 - tail) * rounds) - 1]


def tables(runs: JsonlLog, scores: JsonlLog, types: dict[str, str]) -> str:
    run = {(r["question"], r["arm"]): r for r in runs.rows() if r["valid"]}
    score = {(s["question"], s["arm"]): s for s in scores.rows()}
    ids = sorted({q for q, _ in score})
    arms = [a for a in ARMS if any(arm == a for _, arm in score)]
    out = ["| | correct % | complete % | overall | sec (median) | turns | context peak | list $ per question | timeouts |",
           "|---|---|---|---|---|---|---|---|---|"]
    for arm in arms:
        s, r = [score[q, arm] for q in ids], [run[q, arm] for q in ids]
        out.append(
            f"| {arm} | {100 * mean(x['correct'] for x in s):.1f} | {100 * mean(x['completeness'] for x in s):.1f} "
            f"| {100 * mean(x['overall'] for x in s):.1f} | {median(x['seconds'] for x in r):.0f} "
            f"| {mean(x['turns'] for x in r):.1f} | {mean(x['context_peak'] for x in r):.0f} "
            f"| {mean(x['list_cost_usd'] for x in r):.4f} | {sum(x['timed_out'] for x in r)} |")
    out += ["", "| type | n | " + " | ".join(arms) + " |", "|---|---|" + "---|" * len(arms)]
    by_type = defaultdict(list)
    for q in ids:
        by_type[types[q]].append(q)
    for kind, qs in by_type.items():
        out.append(f"| {kind} | {len(qs)} | " + " | ".join(
            str(sum(score[q, arm]["correct"] for q in qs)) for arm in arms) + " |")
    out.append("")
    for wiki, other in [(w, o) for w in ("wiki", "wiki_raw") if w in arms for o in arms if o not in (w, "wiki")]:
        low, high = paired_interval([score[q, wiki]["correct"] for q in ids], [score[q, other]["correct"] for q in ids])
        out.append(f"{wiki} - {other}: 90% interval {100 * low:+.1f} .. {100 * high:+.1f} points")
    return "\n".join(out)
