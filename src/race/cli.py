"""Command line entry point: race <command>."""
import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from race.archive import iter_docs
from race.arms import QUERY_SKILL, load_arms
from race.base_builder import choose_docs, write_base
from race.bm25_index import Bm25Index
from race.experiment import run
from race.graph_builder import build_graph
from race.jsonl_log import JsonlLog
from race.judge import judge
from race.question import Question, load_questions
from race.question_sampler import sample
from race.report import tables
from race.wiki_builder import build_wiki

DATA = Path("data")
SEED = 20261223
LARGE_DOCS = 400
FROZEN = DATA / "runs/frozen.txt"


def picked(name: str) -> list[Question]:
    ids = json.loads((DATA / "sample.json").read_text())[name.removesuffix("_l")]
    known = {q.id: q for q in load_questions(DATA / "source/questions.jsonl")}
    return [known[i] for i in ids]


def fingerprint() -> str:
    files = [*sorted(Path("prompts").iterdir()), Path("src/race/arms.py"), Path("src/race/experiment.py"),
             Path("src/race/judge.py"), DATA / "arms/haiku/haiku.rag.yaml", QUERY_SKILL]
    return hashlib.sha256(b"".join(f.read_bytes() for f in files)).hexdigest()


def base() -> None:
    archive = DATA / "source/all_documents.zip"
    index = Bm25Index(DATA / "source/full.db")
    if index.count() == 0:
        index.add(iter_docs(archive))
    chosen = sample(load_questions(DATA / "source/questions.jsonl"), SEED)
    small = choose_docs(chosen.main, chosen.pilot, index)
    grown = choose_docs(chosen.large, chosen.pilot, index, LARGE_DOCS, keep=small)
    for asked, ids, name in ((chosen.main, small, "base_s"), (chosen.large, grown, "base_l")):
        size = write_base(ids, archive, DATA / name)
        gold = {d for q in asked + chosen.pilot for d in q.doc_ids}
        print(f"{name}: {len(ids)} docs, {size} chars, required {len(gold)}")
    (DATA / "sample.json").write_text(json.dumps({
        "main": [q.id for q in chosen.main], "pilot": [q.id for q in chosen.pilot], "docs": small,
        "large": [q.id for q in chosen.large], "docs_large": grown}, indent=1))


def ask(name: str, only: list[str] | None = None, workers: int = 4) -> None:
    if not name.startswith("pilot") and (not FROZEN.exists() or FROZEN.read_text() != fingerprint()):
        raise SystemExit("prompts or arm settings differ from the frozen ones; run `race freeze` after the pilot")
    arms = [a for a in load_arms(DATA, "l" if name in ("large", "pilot_l") else "s") if not only or a.name in only]
    left = run(picked(name), arms, JsonlLog(DATA / f"runs/{name}.jsonl"), seed=SEED, workers=workers)
    print("no valid run:", left or "none")


def score(name: str) -> None:
    questions = {q.id: q for q in picked(name)}
    log = JsonlLog(DATA / f"runs/{name}_scores.jsonl")
    done = {(s["question"], s["arm"]) for s in log.rows()}

    def one(row: dict) -> None:
        s = judge(questions[row["question"]], row["text"])
        log.append({"question": row["question"], "arm": row["arm"], "correct": s.correct, "facts": s.facts,
                    "completeness": s.completeness, "overall": s.overall, "reason": s.reason})

    todo = [r for r in JsonlLog(DATA / f"runs/{name}.jsonl").rows()
            if r["valid"] and (r["question"], r["arm"]) not in done]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, todo))


def report(name: str) -> None:
    print(tables(JsonlLog(DATA / f"runs/{name}.jsonl"), JsonlLog(DATA / f"runs/{name}_scores.jsonl"),
                 {q.id: q.type for q in picked(name)}))


def main() -> None:
    parser = argparse.ArgumentParser(prog="race")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("base")
    commands.add_parser("freeze")
    build = commands.add_parser("wiki")
    build.add_argument("work", type=Path)
    build.add_argument("--batches", type=int)
    build.add_argument("--large", action="store_true", help="grow a copy of the small wiki")
    graph = commands.add_parser("graph")
    graph.add_argument("work", type=Path)
    graph.add_argument("--batches", type=int)
    for name in ("ask", "score", "report"):
        command = commands.add_parser(name)
        command.add_argument("set", choices=["pilot", "main", "pilot_l", "large"])
        if name == "ask":
            command.add_argument("--arms", nargs="+")
            command.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.command == "base":
        base()
    elif args.command == "freeze":
        FROZEN.write_text(fingerprint())
    elif args.command == "wiki":
        if args.large:
            build_wiki(DATA / "base_l", args.work, JsonlLog(DATA / "runs/wiki_build_l.jsonl"), args.batches,
                       grown_from=DATA / "base_s")
        else:
            build_wiki(DATA / "base_s", args.work, JsonlLog(DATA / "runs/wiki_build.jsonl"), args.batches)
    elif args.command == "graph":
        build_graph(DATA / "base_l", args.work, JsonlLog(DATA / "runs/graph_build_l.jsonl"), args.batches)
    elif args.command == "ask":
        ask(args.set, args.arms, args.workers)
    else:
        {"score": score, "report": report}[args.command](args.set)
