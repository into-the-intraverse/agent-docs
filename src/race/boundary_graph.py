"""Research graph over one team's knowledge in PostHog: python -m race.boundary_graph <work folder> [--workers 6] [--steps N]."""
import argparse
import json
import re
import shutil
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from race.boundary_base import TEAM_WORDS
from race.boundary_tasks import HOME
from race.claude_call import call_claude
from race.graph_builder import LINK_BATCH, PROMPTS, SOURCE, TOOLS, _counts, weakly_linked
from race.jsonl_log import JsonlLog
from race.wiki_builder import MODEL

CHARS, FILES = 120_000, 15  # of one step


def belongs(name: str, text: str, words: re.Pattern) -> bool:
    """Named after the team's products; pull requests only from the last year of the snapshot."""
    if name.startswith("history/") and not name.startswith("history/2026/"):
        return False
    return bool(words.search(name) or words.search("\n".join(text.split("\n")[:3])))


def groups(sizes: list[tuple[str, int]]) -> list[list[str]]:
    result, total = [], 0
    for name, size in sizes:
        if not result or len(result[-1]) == FILES or total + size > CHARS:
            result.append([])
            total = 0
        result[-1].append(name)
        total += size
    return result


def prepare(work: Path, home: Path = HOME / "posthog") -> None:
    work.mkdir(parents=True)
    places = [home / "history" / "2026", home / "site" / "contents",
              *(home / part for part in ("code", "sdk-js", "sdk-python", "sdk-ios", "sdk-android"))]
    for place in places:
        for path in place.rglob("*.md*"):
            name = path.relative_to(home).as_posix()
            if path.is_file() and "node_modules" not in path.parts and belongs(
                    name, path.read_text(encoding="utf-8", errors="replace"), TEAM_WORDS["posthog"]):
                target = work / "raw" / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(path, target)
    subprocess.run([sys.executable, SOURCE / "scripts/install.py", "--project", work], check=True, capture_output=True)
    (work / "CLAUDE.md").unlink()
    shutil.copy(Path(__file__).with_name("graph_load.py"), work)
    db = sqlite3.connect(work / ".rg/graph.db")
    db.execute("PRAGMA journal_mode=WAL")  # several builders write at once
    db.close()


def build(work: Path, log: JsonlLog, workers: int, steps: int | None) -> None:
    """Resumable: finished steps are read from the log."""
    done = {row["step"] for row in log.rows()}

    def step(name: str, prompt: str) -> None:
        if name in done:
            return
        try:
            result = call_claude(prompt.replace("batch.json", f"batch-{name}.json"), model=MODEL, cwd=work,
                                 tools=TOOLS, timeout=3600)
        except Exception as error:
            print(f"FAILED {name}: {error}"[:400], flush=True)
            return
        if result.timed_out or (work / f"batch-{name}.json").exists():
            print(f"FAILED {name}: timed out or batch not loaded", flush=True)
            return
        log.append({"step": name, **asdict(result), **_counts(work)})
        print(name, _counts(work), f"{result.seconds:.0f}s ${result.list_cost_usd:.2f}", flush=True)

    def run(kind: str, chunks: list[list[str]], template: str, key: str) -> None:
        text = (PROMPTS / template).read_text(encoding="utf-8")
        with ThreadPoolExecutor(workers) as pool:
            list(pool.map(lambda job: step(f"{kind}-{job[0]}", text.format(**{key: "\n".join(job[1])})),
                          list(enumerate(chunks))[:steps]))

    files = sorted(p for p in (work / "raw").rglob("*") if p.is_file())
    run("ingest", groups([(p.relative_to(work).as_posix(), p.stat().st_size) for p in files]),
        "graph_ingest.txt", "files")
    if steps is not None:
        return
    plan = work / ".rg/link_plan.txt"
    if not plan.exists():
        plan.write_text("\n".join(weakly_linked(work)), encoding="utf-8")
    weak = plan.read_text(encoding="utf-8").splitlines()
    run("link", [weak[i:i + LINK_BATCH] for i in range(0, len(weak), LINK_BATCH)], "graph_link.txt", "nodes")


def publish(work: Path, target: Path) -> None:
    """Copy for the agents: sources are paths in their folder, where there is no `raw/`."""
    target.mkdir()
    shutil.copytree(work / ".rg", target, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.db*", "link_plan.txt"))
    db = sqlite3.connect(work / ".rg/graph.db")
    db.execute("VACUUM INTO ?", (str(target / "graph.db"),))
    db.close()
    db = sqlite3.connect(target / "graph.db")
    db.execute("""UPDATE nodes SET metadata = replace(metadata, '"raw/', '"')""")
    db.commit()
    db.close()
    server = {"command": Path("data/arms/haiku/.venv/Scripts/python.exe").resolve().as_posix(),
              "args": [Path(__file__).with_name("graph_server.py").as_posix(), target.resolve().as_posix()]}
    (target / "mcp.json").write_text(json.dumps({"mcpServers": {"graph": server}}), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--steps", type=int)
    parser.add_argument("--publish", type=Path, help="only copy the finished graph to this folder")
    args = parser.parse_args()
    if args.publish:
        return publish(args.work, args.publish)
    if not args.work.exists():
        prepare(args.work)
    build(args.work, JsonlLog(HOME / "posthog/graph_build.jsonl"), args.workers, args.steps)


if __name__ == "__main__":
    main()
