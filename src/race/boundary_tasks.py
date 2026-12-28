"""Real-work tasks of the boundary research."""
import json
from dataclasses import dataclass
from pathlib import Path

HOME = Path("data/boundary")


@dataclass(frozen=True)
class BoundaryTask:
    id: str
    setup: str
    kind: str
    request: str
    facts: str
    must: tuple[str, ...]
    wrong: tuple[str, ...]


def load_tasks(setup: str, home: Path = HOME, folder: str = "tasks") -> list[BoundaryTask]:
    tasks = []
    for path in sorted((home / setup).glob(f"*/{folder}/*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        if raw.get("drop"):
            continue
        if not raw["must"] or not raw["facts"].strip():
            raise ValueError(f"{raw['id']}: no statements or no facts")
        tasks.append(BoundaryTask(raw["id"], raw["setup"], raw["kind"], raw["request"], raw["facts"],
                                  tuple(m["what"] for m in raw["must"]), tuple(raw.get("wrong", []))))
    if len({t.id for t in tasks}) != len(tasks):
        raise ValueError("duplicate task ids")
    return tasks


def prompt_for(task: BoundaryTask, arm: str) -> str:
    if arm != "fact":
        return task.request
    return f"{task.request}\n\nWhat you need to know from the project:\n{task.facts}"


def score(marks_must: list[bool | None], marks_wrong: list[bool]) -> dict:
    """`share`: found places; `solved`: all of them and no real mistake. None: the statement does not apply."""
    marks_must = [m for m in marks_must if m is not None]
    if not marks_must:
        raise ValueError("no statement applies to this work")
    return {"share": sum(marks_must) / len(marks_must), "solved": all(marks_must) and not any(marks_wrong),
            "mistakes": sum(marks_wrong)}
