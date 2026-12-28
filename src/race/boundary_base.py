"""Put together the folder an agent sees in one setup."""
import json
import re
import shutil
import subprocess
from pathlib import Path

from race.boundary_tasks import HOME
from race.workspace import Workspace

PARTS = {"posthog": ["code", "site", "sdk-js", "sdk-python", "sdk-ios", "sdk-android"],
         "cdda": ["code"], "personal": ["code"]}
CLOSED_BEFORE = "2026-10-15"
KNOWLEDGE = {
    "posthog": "The product's code is in `code/`, the SDKs in `sdk-*/`. The written knowledge is in `site/contents/` "
               "(product docs, company handbook, team pages, marketing, blog), in the documents next to the code, and "
               "in `history/` (finished pull requests with their reasons and discussion, one file each).",
    "cdda": "The game is in `code/`: C++ in `src/`, game data in `data/json/`, documentation in `doc/`. `history/` "
            "holds the finished pull requests with their reasons, rejected alternatives and discussion, one file each.",
    "personal": "The project is in `code/`: source, `docs/`, `wiki/`, `atoms/`. `history/commits/` and "
                "`history/tasks/` hold the commit messages and the task tracker, one file each.",
}
TEAM_WORDS = {"posthog": re.compile(r"feature[ _-]?flags?|experiments?|surveys?", re.I)}
FOLLOW = "Changes have to follow what the project has already decided and written down."
ALWAYS_LOADED = {"posthog": ["code/AGENTS.md", "site/AGENTS.md"], "cdda": [], "personal": ["code/CLAUDE.md"]}


def history_files(rows: list[dict], closed_before: str) -> dict[str, str]:
    files = {}
    for row in rows:
        if row["closed"][:10] < closed_before:
            title = re.sub(r"[^a-z0-9]+", "-", row["text"].split("\n", 1)[0].lower()).strip("-")[:60].strip("-")
            files.setdefault(row["number"], (f"{row['closed'][:4]}/{row['number']}-{title or 'untitled'}.md", row["text"]))
    return dict(files.values())


def write_history(setup: str, target: Path) -> int:
    rows = [json.loads(line) for log in sorted((HOME / setup).glob("prs*/**/prs.jsonl"))
            for line in log.read_text(encoding="utf-8").split("\n") if line]
    files = history_files(rows, CLOSED_BEFORE)
    for name, text in files.items():
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        (target / name).write_text(text, encoding="utf-8", newline="\n")
    return len(files)


def without_section(text: str, title: str) -> str:
    """Drop the `## title` section of a Markdown file."""
    start = text.index(f"## {title}\n")
    end = text.find("\n## ", start)
    return text[:start] + (text[end + 1:] if end >= 0 else "")


def claude_md(setup: str, wiki: bool = True) -> str:
    knowledge = KNOWLEDGE[setup] if wiki else KNOWLEDGE[setup].replace(", `wiki/`, `atoms/`", " and `docs/`").replace(
        "source, `docs/` and `docs/`", "source and `docs/`")
    return "\n\n".join([knowledge + " " + FOLLOW, *(f"@{name}" for name in ALWAYS_LOADED[setup])]) + "\n"


def of_team(name: str, text: str, words: re.Pattern) -> bool:
    """Belongs to the team's own base: named after its products, or speaks of them at least three times."""
    title = "\n".join(text.split("\n")[:3])
    return bool(words.search(name) or words.search(title)) or len(words.findall(text)) >= 3


def drop_other_teams(root: Path, setup: str) -> None:
    for folder in ("history", "site/contents"):
        for path in (root / folder).rglob("*.md*"):
            if not of_team(path.relative_to(root).as_posix(), path.read_text(encoding="utf-8", errors="replace"),
                           TEAM_WORDS[setup]):
                path.unlink()


def create_slot(setup: str, root: Path, variant: str) -> Workspace:
    """`full`: everything; `code`: the same sources without any document or history; `nowiki`: full without the wiki;
    `slice`: the written knowledge outside the code only as far as it is about the team's products."""
    home = HOME / setup
    drop = [".git"] + {"full": [], "slice": [], "nowiki": ["wiki", "atoms", "raw", ".wiki", "index.md"],
                       "code": ["*.md", "*.mdx", "wiki", "atoms", "raw", "doc", "docs", "contents"]}[variant]
    for part in PARTS[setup]:
        shutil.copytree(home / part, root / part, ignore=shutil.ignore_patterns(*drop))
    if variant != "code":
        shutil.copytree(home / "history", root / "history")
        (root / "CLAUDE.md").write_text(claude_md(setup, variant != "nowiki"), encoding="utf-8", newline="\n")
    if variant == "slice":
        drop_other_teams(root, setup)
    if variant == "nowiki":
        rules = root / "code" / "CLAUDE.md"
        rules.write_text(without_section(rules.read_text(encoding="utf-8"), "Project memory"), encoding="utf-8", newline="\n")
    return commit_slot(root)


def commit_slot(root: Path) -> Workspace:
    space = Workspace(root)
    subprocess.run(["git", "init", "-q", "-b", "master"], cwd=root, check=True)
    for key, value in {"core.autocrlf": "false", "core.longpaths": "true", "core.fsmonitor": "false",
                       "core.untrackedCache": "true", "gc.auto": "0"}.items():
        space._git("config", key, value)
    space._git("add", "-A", "-f")
    space._git("-c", "user.name=race", "-c", "user.email=1394349+into-the-intraverse@users.noreply.github.com",
               "commit", "-q", "--no-verify", "-m", "snapshot")
    return space
