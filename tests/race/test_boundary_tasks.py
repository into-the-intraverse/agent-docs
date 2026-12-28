import json

import pytest

from race.boundary_tasks import load_tasks, prompt_for, score

RAW = {"id": "x_01", "setup": "s", "kind": "impact", "request": "Do it", "facts": "Limit is 5",
       "must": [{"id": "m1", "what": "limit changed"}], "wrong": ["price changed"]}


def save(tmp_path, author, raw):
    folder = tmp_path / "s" / author / "tasks"
    folder.mkdir(parents=True)
    (folder / f"{raw['id']}.json").write_text(json.dumps(raw))


def test_tasks_of_all_authors_are_loaded(tmp_path):
    save(tmp_path, "a", RAW)
    save(tmp_path, "b", RAW | {"id": "x_02"})
    assert [t.id for t in load_tasks("s", tmp_path)] == ["x_01", "x_02"]


def test_same_id_twice_is_refused(tmp_path):
    save(tmp_path, "a", RAW)
    save(tmp_path, "b", RAW)
    with pytest.raises(ValueError):
        load_tasks("s", tmp_path)


def test_only_the_fact_group_gets_the_facts(tmp_path):
    save(tmp_path, "a", RAW)
    task = load_tasks("s", tmp_path)[0]
    assert prompt_for(task, "grep") == "Do it" and "Limit is 5" in prompt_for(task, "fact")


def test_a_real_mistake_spoils_a_complete_answer():
    assert score([True, True], [False])["solved"]
    assert not score([True, True], [True])["solved"]
    assert score([True, False], [])["share"] == 0.5


def test_a_second_task_folder_is_separate_and_skips_dropped_tasks(tmp_path):
    folder = tmp_path / "s" / "a" / "tasks_v2"
    folder.mkdir(parents=True)
    raw = {"setup": "s", "kind": "rule", "request": "r", "facts": "f", "must": [{"what": "w"}]}
    for name, extra in (("x_01", {}), ("x_02", {"drop": True})):
        (folder / f"{name}.json").write_text(json.dumps(raw | {"id": name} | extra), encoding="utf-8")
    assert load_tasks("s", tmp_path) == []
    assert [t.id for t in load_tasks("s", tmp_path, folder="tasks_v2")] == ["x_01"]


def test_statements_that_do_not_apply_neither_help_nor_hurt():
    assert score([True, None, False], [False]) == {"share": 0.5, "solved": False, "mistakes": 0}
    assert score([True, None], [False])["solved"]
    with pytest.raises(ValueError):
        score([None], [])
