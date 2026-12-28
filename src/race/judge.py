"""Blind scoring: the judge sees question, gold and answer, never the arm."""
import json
import re
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from race.claude_call import CallResult, call_claude
from race.question import Question

MODEL = "opus"
TRIES = 3
PROMPTS = Path(__file__).parents[2] / "prompts"
FILE_REF = r"(?:(?:wiki|atoms|raw)/[\w./-]+|[\w./-]*dsid_[\w.-]+|\[\[[^\]]+\]\])"


class JudgeFailed(Exception):
    pass


@dataclass(frozen=True)
class Score:
    correct: bool
    facts: list[bool]
    reason: str

    @property
    def completeness(self) -> float:
        return sum(self.facts) / len(self.facts) if self.facts else 1.0

    @property
    def overall(self) -> float:
        return self.correct * self.completeness


def strip_citations(text: str) -> str:
    text = re.sub(r"\n+[ \t]*[*_#> ]*(?:sources?|references?|citations?)\b[ *_]*:[\s\S]*\Z", "", text, flags=re.I)
    text = re.sub(rf"\s*[(\[][^()\[\]\n]*{FILE_REF}[^()\n]*[)\]]", "", text)
    text = re.sub(rf"\s*`?{FILE_REF}`?", lambda m: "." if m.group().endswith(".") else "", text)
    return text.strip()


def ask_judge(prompt: str) -> CallResult:
    return call_claude(prompt, model=MODEL, cwd=Path(tempfile.gettempdir()), tools=[], timeout=300)


def ask_json(prompt: str, valid: Callable[[object], bool], call: Callable[[str], CallResult]):
    for _ in range(TRIES):
        text = call(prompt).text
        found = re.search(r"\{.*\}|\[.*\]", text, re.S)
        try:
            value = json.loads(found.group()) if found else None
        except json.JSONDecodeError:
            continue
        if valid(value):
            return value
    raise JudgeFailed(text)


def fill(name: str, **values: str) -> str:
    """One pass, so braces inside the values are left alone."""
    template = (PROMPTS / name).read_text(encoding="utf-8")
    return re.sub(r"\{(" + "|".join(values) + r")\}", lambda m: values[m.group(1)], template)


def numbered(items: list[str]) -> str:
    return "\n".join(f"{n}. {item}" for n, item in enumerate(items, 1))


def judge(question: Question, answer: str, call: Callable[[str], CallResult] = ask_judge) -> Score:
    answer = strip_citations(answer)
    if not answer:
        return Score(False, [False] * len(question.facts), "no answer")
    verdict = ask_json(
        fill("judge_correct.txt", query=question.text, gold_answer=question.gold, candidate_answer=answer),
        lambda v: isinstance(v, dict) and v.get("aligned") in ("yes", "no"), call)
    facts = ask_json(
        fill("judge_facts.txt", answer=answer, statements=numbered(question.facts)),
        lambda v: isinstance(v, list) and len(v) == len(question.facts) and set(v) <= {"yes", "no"}, call)
    return Score(verdict["aligned"] == "yes", [f == "yes" for f in facts], verdict.get("reason", ""))
