"""Different states of the same knowledge: a cancelled decision marked, not marked, or without its replacement."""
import json
from pathlib import Path

from race.boundary_tasks import HOME
from race.workspace import AUTHOR, Workspace

STATES = ("empty", "lost", "marked")


def load_states(setup: str, home: Path = HOME) -> dict[str, dict[str, list[dict]]]:
    """Task id -> state -> file operations, for the tasks that have states."""
    tasks = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((home / setup).glob("*/tasks_v2/*.json"))]
    return {t["id"]: t["states"] for t in tasks if "states" in t}


def to_snapshot(space: Workspace) -> None:
    """Back to the first commit, also when an earlier run stopped halfway."""
    space._git("reset", "-q", "--hard", space._git("rev-list", "--max-parents=0", "HEAD").strip())
    space._git("clean", "-fdxq")


def apply_state(space: Workspace, operations: list[dict]) -> None:
    """Change the files and commit, so that the agent's diff does not contain the preparation."""
    root = space.root.resolve()
    for op in operations:
        path = (root / op["file"]).resolve()
        if not path.is_relative_to(root):
            raise ValueError(f"outside the folder: {op['file']}")
        if op.get("delete"):
            path.unlink()
            continue
        text = path.read_bytes().decode("utf-8")
        if text.count(op["find"]) != 1:
            raise ValueError(f"{op['file']}: text occurs {text.count(op['find'])} times: {op['find'][:60]}")
        path.write_bytes(text.replace(op["find"], op["replace"]).encode("utf-8"))
    space._git("add", "-A", "-f")
    space._git(*AUTHOR, "commit", "-q", "--no-verify", "--allow-empty", "-m", "state")
