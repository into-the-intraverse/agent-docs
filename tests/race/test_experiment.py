import pytest

from race.arms import Arm
from race.claude_call import CallFailed, CallResult
from race.experiment import run
from race.jsonl_log import JsonlLog
from race.question import Question

QS = [Question(f"q{i}", "basic", f"text{i}", [], "g", ["f"]) for i in range(3)]


def arm(name):
    return Arm(name, None, [], None, None, lambda q: q.text)


def test_resume_skips_done(tmp_path):
    asked = []
    call = lambda a, q: asked.append((a.name, q.id)) or CallResult("ok", 1.0)
    log = JsonlLog(tmp_path / "r.jsonl")
    run(QS, [arm("a"), arm("b")], log, seed=1, call=call)
    assert len(asked) == len(set(asked)) == 6
    run(QS, [arm("a"), arm("b")], log, seed=1, call=call)
    assert len(asked) == 6


def test_outside_reads_are_repeated_twice_then_reported(tmp_path):
    asked = []
    call = lambda a, q: asked.append(q.id) or CallResult("ok", 1.0, outside_paths=["../x"])
    log = JsonlLog(tmp_path / "r.jsonl")
    left = run(QS[:1], [arm("a")], log, seed=1, call=call)
    assert len(asked) == 3 and left == [("q0", "a")]
    assert all(not r["valid"] for r in log.rows())
    run(QS[:1], [arm("a")], log, seed=1, call=call)
    assert len(asked) == 3


def test_call_failed_stops_without_saving(tmp_path):
    def call(a, q):
        raise CallFailed("limit")
    log = JsonlLog(tmp_path / "r.jsonl")
    with pytest.raises(CallFailed):
        run(QS, [arm("a")], log, seed=1, workers=2, call=call)
    assert log.rows() == []


def test_timeout_is_saved_as_valid(tmp_path):
    log = JsonlLog(tmp_path / "r.jsonl")
    run(QS[:1], [arm("a")], log, seed=1, call=lambda a, q: CallResult("", 300.0, timed_out=True))
    assert log.rows()[0]["timed_out"] and log.rows()[0]["valid"]


def test_broken_search_stops_without_saving(tmp_path):
    broken = [{"name": "mcp__haiku-rag__search_documents", "error": "dtype"}]
    log = JsonlLog(tmp_path / "r.jsonl")
    with pytest.raises(CallFailed, match="dtype"):
        run(QS[:1], [arm("a")], log, seed=1, call=lambda a, q: CallResult("ok", 1.0, tool_errors=broken))
    assert log.rows() == []


def test_failed_code_or_missing_file_is_a_normal_part_of_work(tmp_path):
    errors = [{"name": "mcp__haiku-rag__execute_code", "error": "NameError"}, {"name": "Read", "error": "no file"}]
    log = JsonlLog(tmp_path / "r.jsonl")
    run(QS[:1], [arm("a")], log, seed=1, call=lambda a, q: CallResult("ok", 1.0, tool_errors=errors))
    assert log.rows()[0]["valid"]


def test_broken_graph_search_stops_too(tmp_path):
    broken = [{"name": "mcp__graph__search", "error": "locked"}]
    with pytest.raises(CallFailed, match="locked"):
        run(QS[:1], [arm("a")], JsonlLog(tmp_path / "r.jsonl"), seed=1,
            call=lambda a, q: CallResult("ok", 1.0, tool_errors=broken))
