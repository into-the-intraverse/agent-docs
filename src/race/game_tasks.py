"""Tasks about the game documentation, with quotes that prove their answers."""
import json
from dataclasses import dataclass
from pathlib import Path

from race.judge import Score
from race.question import Question


@dataclass(frozen=True)
class Evidence:
    file: str
    quote: str


@dataclass(frozen=True)
class GameTask:
    asked: Question
    role: str
    evidence: list[Evidence]
    searched: str
    question_ru: str
    gold_ru: str


def load_tasks(folder: Path) -> list[GameTask]:
    tasks: dict[str, GameTask] = {}
    for path in sorted(folder.glob("*.json")):
        for r in json.loads(path.read_text(encoding="utf-8")):
            if r["id"] in tasks:
                raise ValueError(f"duplicate id {r['id']}")
            evidence = [Evidence(e["file"], e["quote"]) for e in r["evidence"]]
            asked = Question(r["id"], r["type"], r["question"], sorted({e.file for e in evidence}), r["gold"], r["facts"])
            tasks[r["id"]] = GameTask(asked, r["role"], evidence, r["searched"], r["question_ru"], r["gold_ru"])
    return list(tasks.values())


def problems(task: GameTask, base: Path) -> list[str]:
    found = [] if task.evidence else ["no evidence"]
    for e in task.evidence:
        path = (base / e.file).resolve()
        if not path.is_relative_to(base.resolve()) or not path.is_file():
            found.append(f"no such file: {e.file}")
        elif not e.quote.strip() or e.quote not in path.read_text(encoding="utf-8"):
            found.append(f"quote not in {e.file}: {e.quote[:80]}")
    return found


def passed(task: GameTask, score: Score) -> bool:
    """A list with a missing item is wrong; other answers follow the judge."""
    return score.correct and (task.asked.type != "complete_list" or all(score.facts))
