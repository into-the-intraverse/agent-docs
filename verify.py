"""Recomputes every table of the report from the raw scores: python verify.py  -> docs/tables.md
Standard library only, no network, no model calls. Exit code 1 if a frozen task was changed, or if a run or a score is missing and is not one of the known gaps."""
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).parent
DATA = ROOT / "data"
MAIN = DATA / "boundary"
OUT, PROBLEMS = [], []
# Task files that were frozen, per set; and task x arm x repeat of every run as it was planned.
FROZEN = {"cdda_age_v2": 30, "cdda_balance": 30, "cdda_balance_v2": 30, "cdda_engine": 29, "cdda_engine_v2": 29, "cdda_fresh_v2": 30,
          "personal_main": 30, "personal_main_v2": 30, "posthog_all": 30, "posthog_all_v2": 30, "posthog_fresh_v2": 30,
          "posthog_team": 30, "posthog_team_v2": 30}
PLANNED = {
    "personal v2": {"none": 60, "nowiki": 60, "grep": 60, "fact": 60}, "personal v1": {"none": 60, "nowiki": 60, "grep": 60, "fact": 60},
    "cdda v1": {"none": 118, "grep": 118, "fact": 118}, "cdda v2": {"none": 118, "grep": 118, "fact": 118},
    "posthog v2": {"none": 120, "grep": 120, "fact": 120},
    "cdda fresh": {"fact": 60, "grep": 60, "rules": 60, "check": 60},
    "posthog fresh": {"fact": 60, "grep": 60, "rules": 60, "check": 60, "slice": 60},
    "posthog graph": {"graph": 120, "grep": 60}, "cdda age": {"empty": 60, "lost": 60, "grep": 60, "marked": 60},
    "erb short": dict.fromkeys(("wiki", "wiki_raw", "haiku", "bm25", "grep"), 40),
    "erb large": dict.fromkeys(("wiki", "wiki_raw", "graph", "haiku", "bm25", "grep"), 120),
    "ss14 questions": {"grep": 36, "wiki": 36},
    "ss14 pilot": dict.fromkeys(("none", "fact", "silent", "grep", "wiki"), 40),
    "ss14 long": dict.fromkeys(("grep-full", "grep-compacted", "wiki-full", "wiki-compacted"), 40)}
KNOWN_GAPS = {("cdda v1", ("cd_bal_07", "fact", 0)), ("cdda v1", ("cd_bal_07", "none", 0)), ("cdda v2", ("cd_bal_07", "none", 1))}


def rows(path):
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def tasks(setup):
    found = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((MAIN / setup).glob("*/tasks_v2/*.json"))]
    return {t["id"]: t for t in found}


def interval(diffs, rounds=10_000):
    """90% bootstrap interval over tasks, in points. The repeats of one task are averaged before."""
    rng = random.Random(0)
    means = sorted(mean(rng.choices(diffs, k=len(diffs))) for _ in range(rounds))
    return f"{100 * mean(diffs):+.1f} [{100 * means[rounds // 20]:+.1f}..{100 * means[rounds * 19 // 20 - 1]:+.1f}]"


def by_task(scores, field):
    """(task, arm) -> mean of the repeats."""
    values = defaultdict(list)
    for s in scores:
        values[s["task"], s["arm"]].append(field(s) if callable(field) else s[field])
    return {k: mean(v) for k, v in values.items()}


def average(values, ids, arm):
    found = [values[t, arm] for t in ids if (t, arm) in values]
    return f"{100 * mean(found):.1f}" if found else "–"


def compare(values, ids, a, b, scale=1.0):
    return interval([values[t, a] - scale * values[t, b] for t in ids if (t, a) in values and (t, b) in values])


def title(text):
    OUT.extend(["", f"## {text}", ""])


def table(head, lines):
    OUT.append("| " + " | ".join(head) + " |")
    OUT.append("|" + "---|" * len(head))
    OUT.extend("| " + " | ".join(str(c) for c in line) + " |" for line in lines)
    OUT.append("")


def check_scored(name, runs, scores, key):
    """Every task of an arm must have the same number of runs, and every run a score."""
    ran, scored = Counter(key(r) for r in runs if not r.get("timed_out")), Counter(key(s) for s in scores)
    double = [k for k, n in (ran + Counter()).items() if n > 1] + [k for k, n in scored.items() if n > 1]
    missing = sorted(set(ran) - set(scored))
    if double:
        PROBLEMS.append(f"{name}: duplicates {double[:5]}")
    never = []
    if len(next(iter(ran))) == 3:
        for arm in {k[1] for k in ran}:
            mine = [k for k in ran if k[1] == arm]
            never += [(t, arm, n) for t in {k[0] for k in mine} for n in {k[2] for k in mine} if (t, arm, n) not in ran]
    gaps = Counter(k[1] for n, k in KNOWN_GAPS if n == name and k in never)
    for arm in PLANNED[name].keys() | {k[1] for k in ran}:
        have, plan = sum(k[1] == arm for k in ran), PLANNED[name].get(arm, 0)
        if have + gaps[arm] != plan:
            PROBLEMS.append(f"{name}: arm {arm} has {have} runs, planned {plan}")
    for s in scores:
        if "must" in s:
            must = [m for m in s["must"] if m is not None]
            if s["solved"] != (all(must) and not any(s["wrong"])) or abs(s["share"] - mean(must)) > 1e-9:
                PROBLEMS.append(f"{name}: the verdict does not follow from the marks {key(s)}")
    PROBLEMS.extend(f"{name}: no score {k}" for k in missing if (name, k) not in KNOWN_GAPS)
    PROBLEMS.extend(f"{name}: no run {k}" for k in never if (name, k) not in KNOWN_GAPS)
    show = lambda keys: ", ".join(" ".join(map(str, k)) for k in sorted(keys)) or "none"
    return [name, len(ran), len(scored), show(missing), show(never)]


def frozen():
    title("0. Integrity")
    lines = []
    for stem, planned in FROZEN.items():
        path = MAIN / f"frozen/{stem}.txt"
        listed = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        if len(listed) != planned:
            PROBLEMS.append(f"frozen list {stem}: {len(listed)} files, expected {planned}")
        same = private = 0
        for line in listed:
            digest, name = line.split(" *")
            if "/personal/" in name:
                private += 1
            elif not (ROOT / name).exists():
                PROBLEMS.append(f"frozen task is missing: {name}")
            elif hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest:
                same += 1
            else:
                PROBLEMS.append(f"changed after freezing: {name}")
        lines.append([path.stem, same, private])
    table(["Task set", "hash matches", "closed, cannot be checked"], lines)


def main_test():
    sets = {"personal": "Personal project", "cdda": "Cataclysm: DDA", "ph_all": "PostHog, whole company", "ph_team": "PostHog, one team"}
    scores, kinds, of_set, cost, coverage = [], {}, {}, defaultdict(list), []
    for setup in ("personal", "cdda", "posthog"):
        found = rows(MAIN / setup / "v2_scores.jsonl")
        runs = found if setup == "personal" else rows(MAIN / setup / "v2.jsonl")
        key = lambda r: (r["task"], r["arm"], r["repeat"])
        coverage.append(check_scored(f"{setup} v2", runs, found, key))
        scores += found
        kinds |= {s["task"]: s["kind"] for s in found} if setup == "personal" else {k: t["kind"] for k, t in tasks(setup).items()}
        for r in runs:
            calls = r["calls"] if setup == "personal" else len(r["tool_calls"])
            cost[r["arm"]].append((r["list_cost_usd"], calls, r["context_peak"]))
    ids = sorted({s["task"] for s in scores})
    for t in ids:
        of_set[t] = "personal" if t[:2] == "pl" else "cdda" if t[:2] == "cd" else t[:-3]
    solved, share = by_task(scores, "solved"), by_task(scores, "share")
    groups = [("**All**", ids), ("**All without the personal project**", [t for t in ids if of_set[t] != "personal"])]
    groups += [(label, [t for t in ids if of_set[t] == name]) for name, label in sets.items()]

    title("1. Main test: fully solved, %")
    table(["Set", "tasks", "code only", "search", "facts handed over", "search − code", "search − facts", "search − 0.9 × facts"],
          [[label, len(g), *(average(solved, g, a) for a in ("none", "grep", "fact")), compare(solved, g, "grep", "none"),
            compare(solved, g, "grep", "fact"), compare(solved, g, "grep", "fact", 0.9)] for label, g in groups])
    title("2. Main test: share of requirements met, %")
    table(["Set", "tasks", "code only", "search", "facts handed over", "search − facts", "search − 0.9 × facts"],
          [[label, len(g), *(average(share, g, a) for a in ("none", "grep", "fact")),
            compare(share, g, "grep", "fact"), compare(share, g, "grep", "fact", 0.9)] for label, g in groups])
    title("3. By kind of task: fully solved, %")
    lines = []
    for kind in ("past_decision", "why", "impact", "rule", "cross_team"):
        g = [t for t in ids if kinds[t] == kind]
        lines.append([kind, len(g), *(average(solved, g, a) for a in ("none", "grep", "fact")), compare(solved, g, "grep", "none")])
    table(["Kind", "tasks", "code only", "search", "facts handed over", "search − code"], lines)
    title("4. Price of one run")
    table(["Setup", "runs", "$ at list prices, mean", "tool calls, median", "context peak, median"],
          [[a, len(cost[a]), f"{mean(c[0] for c in cost[a]):.3f}", median(c[1] for c in cost[a]), f"{median(c[2] for c in cost[a]):.0f}"]
           for a in ("none", "grep", "fact")])
    title("5. The wiki in the personal project")
    g = [t for t in ids if of_set[t] == "personal"]
    table(["", "with wiki", "without wiki", "difference"], [
        ["fully solved", average(solved, g, "grep"), average(solved, g, "nowiki"), compare(solved, g, "grep", "nowiki")],
        ["share of requirements", average(share, g, "grep"), average(share, g, "nowiki"), compare(share, g, "grep", "nowiki")]])
    causes(scores, kinds)
    return coverage


def causes(scores, kinds):
    found = defaultdict(set)
    for path in MAIN.glob("*/diagnosis_v2*.json"):
        for mark in json.loads(path.read_text(encoding="utf-8")):
            if mark["arm"] == "grep":
                found[mark["task"], mark["repeat"]].add(mark["cause"])
    runs = [s for s in scores if s["arm"] == "grep"]
    count, cross, place = Counter(), Counter(), Counter()
    for s in runs:
        if s["solved"]:
            continue
        why = found[s["task"], s["repeat"]]
        if not why:
            PROBLEMS.append(f"no cause named for the unsolved run {s['task']} {s['repeat']}")
        if why & {"not_found", "not_searched", "partial"}:
            name = "search: did not look, did not find, or found only part"
        elif "found_not_applied" in why:
            name = "read the right thing but did not apply or mention it"
        elif "maybe_seen" in why:
            name = "unclear"
        else:
            name = "the test itself: disputable requirement, judge's error, model refusal"
        count[name] += 1
        cross[name] += kinds[s["task"]] == "cross_team"
        place[name, s["task"][:2]] += 1
    title("6. Why tasks with search were not fully solved")
    OUT.append(f"{len(runs)} runs with search, {sum(count.values())} not fully solved. An Opus review named the causes; this is not a measurement.\n")
    table(["Cause", "runs", "personal project", "Cataclysm: DDA", "PostHog", "cross-team, of all"], [[k, n, *(place[k, p] for p in ("pl", "cd", "ph")), cross[k]] for k, n in count.most_common()])


def remedies():
    title("7. Fresh tasks: remedies for \"read but not applied\"")
    coverage, lines = [], []
    for setup, label in (("cdda", "Cataclysm: DDA"), ("posthog", "PostHog, one team")):
        runs, scores = rows(MAIN / setup / "fresh.jsonl"), rows(MAIN / setup / "fresh_scores.jsonl")
        coverage.append(check_scored(f"{setup} fresh", runs, scores, lambda r: (r["task"], r["arm"], r["repeat"])))
        solved, ids = by_task(scores, "solved"), sorted({s["task"] for s in scores})
        for arm in ("fact", "grep", "rules", "check", "slice"):
            mine = [r for r in runs if r["arm"] == arm]
            if mine:
                lines.append([label, arm, average(solved, ids, arm), "" if arm in ("grep",) else compare(solved, ids, arm, "grep"),
                              f"{mean(r['list_cost_usd'] for r in mine):.3f}", median(len(r["tool_calls"]) for r in mine)])
    table(["Project", "setup", "solved, %", "minus search", "$", "tool calls"], lines)
    return coverage


def graph():
    title("8. Graph")
    known = tasks("posthog")
    own, fresh = rows(MAIN / "posthog/graph_scores.jsonl"), rows(MAIN / "posthog/fresh_scores.jsonl")
    scores = own + [s for s in fresh if s["arm"] == "grep"]
    runs = rows(MAIN / "posthog/graph.jsonl")
    solved = by_task(scores, "solved")
    ids = sorted({s["task"] for s in own if s["arm"] == "graph"})
    groups = [("All", ids), ("Hard (ph_team)", [t for t in ids if t.startswith("ph_team")]),
              ("New (ph_new)", [t for t in ids if t.startswith("ph_new")]),
              ("Cross-team, singled out after the runs", [t for t in ids if known[t]["kind"] == "cross_team"])]
    table(["Tasks", "number", "search", "search and graph", "difference"],
          [[label, len(g), average(solved, g, "grep"), average(solved, g, "graph"), compare(solved, g, "graph", "grep")] for label, g in groups])
    mine = [r for r in runs if r["arm"] == "graph"]
    grep = [r for r in runs if r["arm"] == "grep"] + [r for r in rows(MAIN / "posthog/fresh.jsonl") if r["arm"] == "grep"]
    used = Counter(name for r in mine for name in {c["name"].split("__")[-1] for c in r["tool_calls"] if c["name"].startswith("mcp__")})
    build = rows(MAIN / "posthog/graph/build.jsonl")
    OUT.append(f"{len(mine)} runs with the graph; number of runs that called each graph tool: {dict(sorted(used.items()))}. Price per task: graph ${mean(r['list_cost_usd'] for r in mine):.3f}, "
               f"search ${mean(r['list_cost_usd'] for r in grep):.3f}. Build: {len(build)} steps, ${sum(b['list_cost_usd'] for b in build):.0f}, "
               f"{sum(b['seconds'] for b in build) / 3600:.1f} agent hours; nodes {len(rows(MAIN / 'posthog/graph/nodes.jsonl'))}, "
               f"edges {len(rows(MAIN / 'posthog/graph/edges.jsonl'))}.")
    return [check_scored("posthog graph", runs, own, lambda r: (r["task"], r["arm"], r["repeat"]))]


def cancelled():
    title("9. Cancelled decisions")
    known = tasks("cdda")
    runs, scores = rows(MAIN / "cdda/age.jsonl"), rows(MAIN / "cdda/age_scores.jsonl")
    solved, share, trap = by_task(scores, "solved"), by_task(scores, "share"), by_task(scores, lambda s: s["wrong"][0])
    ids = sorted({s["task"] for s in scores})
    states = ("empty", "lost", "grep", "marked")
    table(["State of the base", "solved, %", "repeated the cancelled decision, %", "share of requirements, %", "$", "tool calls"],
          [[a, average(solved, ids, a), average(trap, ids, a), average(share, ids, a),
            f"{mean(r['list_cost_usd'] for r in runs if r['arm'] == a):.3f}", median(len(r["tool_calls"]) for r in runs if r["arm"] == a)] for a in states])
    table(["Comparison", "solved", "repeated the cancelled decision"],
          [[f"{a} − {b}", compare(solved, ids, a, b), compare(trap, ids, a, b)] for a, b in (("marked", "grep"), ("grep", "lost"), ("lost", "empty"))])
    table(["Does the code show the decision", "tasks", *states],
          [[c, len(g), *(average(solved, g, a) for a in states)] for c in ("yes", "partly", "no") for g in [[t for t in ids if known[t]["code_shows"] == c]]])
    key = {k["n"]: k for k in json.loads((MAIN / "cdda/age_key.json").read_text(encoding="utf-8"))}
    marks = json.loads((MAIN / "cdda/age_check/marks.json").read_text(encoding="utf-8"))
    ok = lambda must, wrong: all(m for m in must if m is not None) and not any(wrong)
    word = {"yes": True, "no": False, "na": None}
    same = sum(ok(key[m["n"]]["must"], key[m["n"]]["wrong"]) == ok([word[x] for x in m["must"]], [word[x] for x in m["wrong"]]) for m in marks)
    OUT.append(f"Blind check of the judge: the verdict \"solved\" matched in {same} of {len(marks)}.")
    return [check_scored("cdda age", runs, scores, lambda r: (r["task"], r["arm"], r["repeat"]))]


def first_wording():
    title("10. The same tasks with the first, more precise wording: fully solved, %")
    lines, coverage = [], []
    for setup in ("personal", "cdda"):
        scores = rows(MAIN / setup / "main_scores.jsonl")
        solved, ids = by_task(scores, "solved"), sorted({s["task"] for s in scores})
        lines.append([setup, len(ids), *(average(solved, ids, a) for a in ("none", "nowiki", "grep", "fact"))])
        runs = scores if setup == "personal" else rows(MAIN / setup / "main.jsonl")
        coverage.append(check_scored(f"{setup} v1", runs, scores, lambda r: (r["task"], r["arm"], r["repeat"])))
    table(["Project", "tasks", "code only", "without wiki", "search", "facts handed over"], lines)
    return coverage


def company_docs():
    title("11. Questions about company documents (EnterpriseRAG-Bench)")
    coverage = []
    for name, label in (("short", "100 documents"), ("large", "400 documents")):
        runs, scores = rows(DATA / f"erb/{name}.jsonl"), rows(DATA / f"erb/{name}_scores.jsonl")
        valid = [r for r in runs if r["valid"]]
        coverage.append(check_scored(f"erb {name}", valid, scores, lambda r: (r["question"], r["arm"])))
        as_task = [{**s, "task": s["question"]} for s in scores]
        right, ids = by_task(as_task, "correct"), sorted({s["question"] for s in scores})
        OUT.append(f"**{label}, {len(ids)} questions**\n")
        arms = [a for a in ("haiku", "grep", "bm25", "graph", "wiki_raw", "wiki") if any(s["arm"] == a for s in scores)]
        table(["Setup", "correct, %", "completeness, %", "minus grep", "$ per question"],
              [[a, average(right, ids, a), f"{100 * mean(s['completeness'] for s in scores if s['arm'] == a):.0f}",
                "" if a == "grep" else compare(right, ids, a, "grep"), f"{mean(r['list_cost_usd'] for r in valid if r['arm'] == a):.3f}"] for a in arms])
        OUT.append(f"Wiki with sources minus haiku.rag: {compare(right, ids, 'wiki_raw', 'haiku')}. The lower end of the 90% interval is the one-sided 95% bound.\n")
    return coverage


def game_docs():
    title("12. Game documentation (Space Station 14)")
    kept = json.loads((DATA / "ss14/kept.json").read_text(encoding="utf-8"))
    ids = [q for group in kept.values() for q in group] if isinstance(kept, dict) else kept
    lines, coverage = [], []
    for arm in ("grep", "wiki"):
        scores = [s for s in rows(DATA / f"ss14/{arm}_scores.jsonl") if s["question"] in ids]
        cost = mean(r["list_cost_usd"] for r in rows(DATA / f"ss14/{arm}.jsonl"))
        lines.append([arm, len(scores), sum(s["correct"] for s in scores), sum(all(s["facts"]) for s in scores), f"{cost:.3f}"])
    both = lambda kind: [r for arm in ("grep", "wiki") for r in rows(DATA / f"ss14/{arm}{kind}.jsonl")]
    coverage.append(check_scored("ss14 questions", both(""), both("_scores"), lambda r: (r["question"], r["arm"])))
    table(["Questions", "total", "correct", "all facts named", "$ per question"], lines)

    pilot, long = rows(DATA / "ss14/work/pilot_scores.jsonl"), rows(DATA / "ss14/work/long_scores.jsonl")
    ruled = [s for s in pilot + long if len(s["marks"]) > 1]
    kept_rules = by_task(ruled, lambda s: mean(v for k, v in s["marks"].items() if k != "done"))
    ids = sorted({s["task"] for s in ruled})
    names = {"none": "no documentation", "silent": "documentation present, not mentioned", "grep": "the same plus one line about it", "fact": "the rule stated in the request",
             "wiki": "wiki plus one line about it", "grep-full": "search, a third of the window filled", "grep-compacted": "search, right after compaction",
             "wiki-full": "wiki, a third of the window filled", "wiki-compacted": "wiki, right after compaction"}
    table(["Working on code", "rules followed, %", "minus the one-line setup"],
          [[label, average(kept_rules, ids, a), "" if a == "grep" else compare(kept_rules, ids, a, "grep")] for a, label in names.items()])
    key = lambda r: (r["task"], r["arm"], r["repeat"])
    return coverage + [check_scored("ss14 pilot", rows(DATA / "ss14/work/pilot.jsonl"), pilot, key), check_scored("ss14 long", rows(DATA / "ss14/work/long.jsonl"), long, key)]


def from_records(evidence):
    """The source is a past change or a file that the code-only setup does not have."""
    path = evidence.split(":")[0]
    return evidence.startswith("PR ") or path.endswith((".md", ".mdx")) or bool({"doc", "docs", "contents"} & set(path.split("/")[:-1]))


def after_publication():
    """Two breakdowns of the public tasks that were made after the results."""
    title("14. Public tasks, two breakdowns made after the results")
    known = {**tasks("cdda"), **tasks("posthog")}
    scores = [s for setup in ("cdda", "posthog") for s in rows(MAIN / setup / "v2_scores.jsonl")]
    ids, arms = sorted({s["task"] for s in scores}), ("none", "grep", "fact")
    solved, share = by_task(scores, "solved"), by_task(scores, "share")
    OUT.append("**Does the task need documents.** The field `needs_docs` in the task files, set by a model. Fully solved, %; the last column is about the share of requirements.\n")
    table(["Needs documents", "tasks", "code only", "search", "facts handed over", "search − facts", "share: search − 0.9 × facts"],
          [[label, len(g), *(average(solved, g, a) for a in arms), compare(solved, g, "grep", "fact"), compare(share, g, "grep", "fact", 0.9)]
           for label, need in (("yes", True), ("no", False)) for g in [[t for t in ids if known[t]["needs_docs"] is need]]])
    recorded = {t for t in ids if any(from_records(m["evidence"]) for m in known[t]["must"])}
    OUT.append(f"In {len(recorded)} of the {len(ids)} tasks at least one requirement has its source in the documentation or the history, "
               f"{sum(not known[t]['needs_docs'] for t in recorded)} of them not marked `needs_docs`.\n")
    groups = json.loads((MAIN / "requirements_need_records.json").read_text(encoding="utf-8"))
    edits, history = ({(t, m) for t, names in groups[k].items() for m in names} for k in ("edit_a_removed_document", "cite_history"))
    lines = []
    for label, dropped in (("none, as in table 1", set()), ("edit a removed document", edits), ("cite history", history), ("both", edits | history)):
        left = by_task(scores, lambda s: not any(s["wrong"]) and all(
            met for met, m in zip(s["must"], known[s["task"]]["must"]) if met is not None and (s["task"], m["id"]) not in dropped))
        lines.append([label, len(dropped), *(average(left, ids, a) for a in arms), compare(left, ids, "grep", "none")])
    impact = [t for t in ids if known[t]["kind"] == "impact"]
    lines.append([f"both, {len(impact)} impact tasks only", "", *(average(left, impact, a) for a in arms), compare(left, impact, "grep", "none")])
    OUT.append("**Without the requirements that rest on records the code-only setup does not have.** All 119 tasks stay; only the requirements in `data/boundary/requirements_need_records.json` are left out. "
               "A model picked them by reading the tasks; the code-only setup met none of them in any run. Fully solved, %.\n")
    table(["Left out", "requirements", "code only", "search", "facts handed over", "search − code"], lines)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.extend(["# Tables recomputed from the raw scores", "", "Written by `python verify.py`. Do not edit by hand. Square brackets hold the 90% interval, in points."])
    frozen()
    coverage = main_test() + remedies() + graph() + cancelled() + first_wording() + company_docs() + game_docs()
    title("13. Is every run scored")
    table(["Series", "runs", "scored", "no score", "no run"], coverage)
    OUT.append("For the personal project only scores are here, so a missing score would look like a missing run.")
    after_publication()
    text = "\n".join(OUT) + "\n"
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs/tables.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)
    print("PROBLEMS:" if PROBLEMS else "No problems found.", *PROBLEMS, sep="\n")
    sys.exit(bool(PROBLEMS))


if __name__ == "__main__":
    main()
