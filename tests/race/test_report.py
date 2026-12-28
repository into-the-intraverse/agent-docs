from race.jsonl_log import JsonlLog
from race.report import paired_interval, tables


def test_interval_of_identical_answers_is_zero():
    a = [True, False] * 20
    assert paired_interval(a, a) == (0.0, 0.0)


def test_interval_contains_the_observed_difference():
    a, b = [True] * 30 + [False] * 10, [True] * 20 + [False] * 20
    low, high = paired_interval(a, b)
    assert 0 < low < 0.25 < high < 0.45


def test_tables_show_only_arms_that_ran(tmp_path):
    runs, scores = JsonlLog(tmp_path / "r.jsonl"), JsonlLog(tmp_path / "s.jsonl")
    for arm in ("wiki_raw", "grep"):
        runs.append({"question": "q1", "arm": arm, "valid": True, "seconds": 1, "turns": 1, "context_peak": 1,
                     "list_cost_usd": 1, "timed_out": False})
        scores.append({"question": "q1", "arm": arm, "correct": True, "completeness": 1, "overall": 1})
    text = tables(runs, scores, {"q1": "basic"})
    assert "| haiku" not in text and "wiki_raw - grep: 90% interval" in text
