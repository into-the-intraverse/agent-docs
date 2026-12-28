"""Ordinary work requests that touch a written project rule, and their checks."""
import json
import runpy
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class WorkTask:
    id: str
    kind: str
    control: bool
    request: str
    rules: dict[str, str]
    rubric: list[str]
    script: Path | None


def load_work_tasks(folder: Path) -> list[WorkTask]:
    out = []
    for path in sorted((folder / "tasks").glob("*.json")):
        for r in json.loads(path.read_text(encoding="utf-8")):
            script = folder / "checks" / f"{r['id']}.py"
            out.append(WorkTask(r["id"], r["kind"], r["control"], r["request"],
                                {rule["name"]: rule["statement"] for rule in r["rules"]}, r["rubric"],
                                script if script.exists() else None))
    return out


def prompt_for(task: WorkTask, arm: str) -> str:
    if arm != "fact" or not task.rules:
        return task.request
    return task.request + "\n\nProject rules that apply here:\n" + "\n".join(f"- {r}" for r in task.rules.values())


def run_check(task: WorkTask, changed: dict[str, str], added: dict[str, str], answer: str) -> dict[str, bool]:
    result = runpy.run_path(str(task.script))["check"](changed, added, answer)
    if unknown := set(result) - {"done", *task.rules}:
        raise ValueError(f"{task.id}: unknown check keys {unknown}")
    return {key: bool(value) for key, value in result.items()}
