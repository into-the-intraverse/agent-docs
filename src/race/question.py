"""Benchmark questions."""
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Question:
    id: str
    type: str
    text: str
    doc_ids: list[str]
    gold: str
    facts: list[str]


def load_questions(path: Path) -> list[Question]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [
        Question(r["question_id"], r["question_type"], r["question"], r["expected_doc_ids"],
                 r["gold_answer"], r["answer_facts"])
        for r in rows
    ]
