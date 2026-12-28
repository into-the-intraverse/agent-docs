import json

import pytest

from race.claude_call import CallFailed, call_claude, parse_events


def tool(name, **args):
    usage = {"input_tokens": 1, "cache_creation_input_tokens": 10, "cache_read_input_tokens": 100, "output_tokens": 5}
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": args}], "usage": usage}}


def result(**extra):
    return {"type": "result", "is_error": False, "result": "answer", "num_turns": 2, "total_cost_usd": 0.01,
            "usage": {"input_tokens": 2, "cache_creation_input_tokens": 20, "cache_read_input_tokens": 200,
                      "output_tokens": 9}} | extra


def parse(*events, cwd="C:/work/arm"):
    return parse_events("\n".join(map(json.dumps, events)), cwd, 1.0)


def test_numbers_are_read():
    r = parse(tool("Read", file_path="C:\\work\\arm\\a.txt"), result())
    assert (r.text, r.turns, r.tokens_in, r.tokens_cache_write, r.tokens_cache_read, r.tokens_out) == (
        "answer", 2, 2, 20, 200, 9)
    assert r.context_peak == 111
    assert r.tool_calls == [{"name": "Read", "input": {"file_path": "C:\\work\\arm\\a.txt"}}]


def test_error_result_raises_call_failed():
    with pytest.raises(CallFailed):
        parse(result(is_error=True, result="You've hit your limit"))


def test_missing_result_raises_call_failed():
    with pytest.raises(CallFailed):
        parse(tool("Read", file_path="a.txt"))


@pytest.mark.parametrize("args", [
    {"file_path": "../x.txt"}, {"file_path": "D:\\other\\x.txt"}, {"path": "C:/work"},
    {"path": "C:/work/arm-2/x"}, {"pattern": "../**/*.md"}, {"pattern": "D:/code/**"},
])
def test_outside_paths_found(args):
    name = "Read" if "file_path" in args else "Glob"
    assert parse(tool(name, **args), result()).outside_paths


@pytest.mark.parametrize("name,args", [
    ("Read", {"file_path": "c:\\WORK\\arm\\sub\\a.txt"}), ("Read", {"file_path": "/c/work/arm/a.txt"}),
    ("Grep", {"pattern": "a/../b|D:/x"}), ("Grep", {"pattern": "x", "path": "wiki", "glob": "*.md"}),
    ("mcp__haiku-rag__search_documents", {"query": "../x"}),
])
def test_inside_paths_are_fine(name, args):
    assert parse(tool(name, **args), result()).outside_paths == []


def test_api_key_stops_everything(monkeypatch, tmp_path):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    with pytest.raises(CallFailed, match="ANTHROPIC_API_KEY"):
        call_claude("hi", model="haiku", cwd=tmp_path, tools=[])


def test_own_long_tool_output_is_not_outside():
    own = "C:\\Users\\me\\.claude\\projects\\C--work-arm\\0d5-1\\tool-results\\b1.txt"
    other = "C:\\Users\\me\\.claude\\projects\\D--other\\0d5-1\\tool-results\\b1.txt"
    assert parse(tool("Read", file_path=own), result()).outside_paths == []
    assert parse(tool("Read", file_path=other), result()).outside_paths == [other]


def test_failed_tool_calls_are_recorded():
    call = {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": "t1", "name": "mcp__haiku-rag__search_documents", "input": {"query": "x"}}]}}
    reply = {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "t1", "is_error": True, "content": "dtype broke"}]}}
    assert parse(call, reply, result()).tool_errors == [
        {"name": "mcp__haiku-rag__search_documents", "error": "dtype broke"}]
    assert parse(call, result()).tool_errors == []
