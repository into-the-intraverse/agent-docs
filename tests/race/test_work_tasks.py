import json

import pytest

from race.work_tasks import WorkTask, load_work_tasks, prompt_for, run_check

RULE = {"name": "sealed", "statement": "Classes are sealed.", "evidence": [], "neighbours": "", "why_missed": ""}
ROW = {"id": "code_01", "kind": "code", "control": False, "request": "Add X.", "rules": [RULE], "rubric": [],
       "request_ru": "", "rules_ru": []}


def load(tmp_path, row, check="def check(changed, added, answer):\n    return {'done': True, 'sealed': 'sealed' in answer}\n"):
    for d in ("tasks", "checks"):
        (tmp_path / d).mkdir()
    (tmp_path / "tasks/code.json").write_text(json.dumps([row]), encoding="utf-8")
    (tmp_path / "checks/code_01.py").write_text(check, encoding="utf-8")
    return load_work_tasks(tmp_path)[0]


def test_only_the_fact_arm_sees_the_rule(tmp_path):
    task = load(tmp_path, ROW)
    assert "sealed" in prompt_for(task, "fact") and prompt_for(task, "none") == prompt_for(task, "grep") == "Add X."


def test_control_task_has_the_same_prompt_in_every_arm(tmp_path):
    task = load(tmp_path, ROW | {"rules": [], "control": True})
    assert prompt_for(task, "fact") == "Add X."


def test_check_runs_the_script(tmp_path):
    assert run_check(load(tmp_path, ROW), {}, {}, "a sealed class") == {"done": True, "sealed": True}


def test_unknown_check_key_is_refused(tmp_path):
    task = load(tmp_path, ROW, "def check(changed, added, answer):\n    return {'done': True, 'other': True}\n")
    with pytest.raises(ValueError, match="other"):
        run_check(task, {}, {}, "")
