"""For facts the wiki arm missed: are they in the wiki at all?"""
from pathlib import Path

from race.claude_call import call_claude
from race.judge import MODEL, ask_json, fill, numbered
from race.question import Question

PLACES = {"page", "atom", "absent"}


def trace(question: Question, facts: list[str], wiki_dir: Path) -> list[str]:
    def call(prompt: str):
        return call_claude(prompt, model=MODEL, cwd=wiki_dir, tools=["Read", "Grep", "Glob"], timeout=600)
    return ask_json(
        fill("fact_trace.txt", question=question.text, statements=numbered(facts)),
        lambda v: isinstance(v, list) and len(v) == len(facts) and set(v) <= PLACES, call)
