import json

import pytest

from race.game_tasks import GameTask, load_tasks, passed, problems
from race.judge import Score

ROW = {"id": "superseded_01", "type": "superseded", "role": "programmer", "question": "Q?", "gold": "G",
       "facts": ["f1", "f2"], "evidence": [{"file": "a/b.md", "quote": "exact text"}], "searched": "s",
       "question_ru": "В?", "gold_ru": "О"}


@pytest.fixture
def base(tmp_path):
    (tmp_path / "base/a").mkdir(parents=True)
    (tmp_path / "base/a/b.md").write_text("some exact text here — да", encoding="utf-8")
    (tmp_path / "secret.md").write_text("exact text", encoding="utf-8")
    return tmp_path / "base"


def write(tmp_path, *rows):
    folder = tmp_path / "candidates"
    folder.mkdir()
    (folder / "superseded.json").write_text(json.dumps(rows), encoding="utf-8")
    return folder


def test_loads_task_as_question(tmp_path):
    task, = load_tasks(write(tmp_path, ROW))
    assert task.asked.id == "superseded_01" and task.asked.text == "Q?" and task.asked.doc_ids == ["a/b.md"]
    assert task.question_ru == "В?"


def test_duplicate_ids_are_refused(tmp_path):
    with pytest.raises(ValueError, match="superseded_01"):
        load_tasks(write(tmp_path, ROW, ROW))


def test_good_quote_has_no_problems(tmp_path, base):
    assert problems(load_tasks(write(tmp_path, ROW))[0], base) == []


@pytest.mark.parametrize("evidence", [
    [], [{"file": "a/b.md", "quote": "Exact text"}], [{"file": "a/none.md", "quote": "exact text"}],
    [{"file": "a/b.md", "quote": "  "}], [{"file": "../secret.md", "quote": "exact text"}]])
def test_bad_evidence_is_reported(tmp_path, base, evidence):
    assert problems(load_tasks(write(tmp_path, ROW | {"evidence": evidence}))[0], base)


@pytest.mark.parametrize("kind,facts,expected", [
    ("complete_list", [True, False], False), ("complete_list", [True, True], True), ("superseded", [True, False], True)])
def test_a_list_must_be_complete(tmp_path, kind, facts, expected):
    task, = load_tasks(write(tmp_path, ROW | {"type": kind}))
    assert passed(task, Score(True, facts, "")) is expected
    assert passed(task, Score(False, [True, True], "")) is False
