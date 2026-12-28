"""Command line for the game documentation test: python -m race.game_cli <command>."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from race.arms import FILE_TOOLS, PROMPTS, Arm, _skill_body
from race.experiment import run
from race.game_tasks import GameTask, load_tasks, passed, problems
from race.jsonl_log import JsonlLog
from race.judge import judge
from race.question import Question
from race.review_page import page
from race.wiki_builder import build_wiki

HOME = Path("data/ss14")
SEED = 20261224
PLUGIN = Path("data/plugin/atomic-wiki-0.7.3").resolve()


def _prompt(question: Question) -> str:
    return (PROMPTS / "game_answer.txt").read_text(encoding="utf-8").replace("{question}", question.text)


def arm(name: str) -> Arm:
    text = (PROMPTS / f"game_{name}.txt").read_text(encoding="utf-8")
    if name == "grep":
        return Arm(name, HOME / "base", FILE_TOOLS, text, None, _prompt)
    if name == "wiki":
        return Arm(name, HOME / "wiki", FILE_TOOLS,
                   text.replace("{skill}", _skill_body(PLUGIN / "skills/query/SKILL.md")), None, _prompt)
    empty = HOME / "empty"
    empty.mkdir(exist_ok=True)
    return Arm(name, empty, [], text, None, _prompt)


def chosen(kept: bool) -> list[GameTask]:
    tasks = load_tasks(HOME / "candidates")
    if not kept:
        return tasks
    ids = json.loads((HOME / "kept.json").read_text())
    return [t for t in tasks if t.asked.id in ids]


def score(name: str) -> None:
    tasks = {t.asked.id: t for t in chosen(False)}
    log = JsonlLog(HOME / f"{name}_scores.jsonl")
    done = {s["question"] for s in log.rows()}

    def one(row: dict) -> None:
        s = judge(tasks[row["question"]].asked, row["text"])
        log.append({"question": row["question"], "arm": name, "correct": passed(tasks[row["question"]], s),
                    "aligned": s.correct, "facts": s.facts, "completeness": s.completeness, "reason": s.reason})

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, [r for r in JsonlLog(HOME / f"{name}.jsonl").rows()
                            if r["valid"] and r["question"] not in done]))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["check", "ask", "score", "page", "wiki"])
    parser.add_argument("--arm", choices=["closed", "grep", "wiki"], default="grep")
    parser.add_argument("--work", type=Path, help="folder outside the project to build the wiki in")
    parser.add_argument("--ids", nargs="+", help="tasks for the page")
    args = parser.parse_args()
    if args.command == "check":
        tasks = chosen(False)
        bad = {t.asked.id: p for t in tasks if (p := problems(t, HOME / "base"))}
        print(len(tasks), "tasks;", bad or "all quotes found")
    elif args.command == "ask":
        asked = [t.asked for t in chosen(args.arm != "closed")]
        print("no valid run:", run(asked, [arm(args.arm)], JsonlLog(HOME / f"{args.arm}.jsonl"), seed=SEED) or "none")
    elif args.command == "wiki":
        build_wiki(HOME / "base", args.work, JsonlLog(HOME / "wiki_build.jsonl"), plugin=PLUGIN, prompts="game_wiki",
                   pattern="*.md")
    elif args.command == "score":
        score(args.arm)
    else:
        (HOME / "review.html").write_text(page([t for t in chosen(True) if t.asked.id in args.ids]), encoding="utf-8")


if __name__ == "__main__":
    main()
