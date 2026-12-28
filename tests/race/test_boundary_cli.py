from race import boundary_cli
from race.boundary_tasks import BoundaryTask
from race.claude_call import CallResult
from race.workspace import Workspace

TASK = BoundaryTask("x_01", "s", "rule", "Do it", "f", ("w",), ())


def fake(monkeypatch, answers):
    seen = []

    def call(prompt, *, cwd, session, **_):
        seen.append((prompt, session, (cwd / "CLAUDE.md").read_text(encoding="utf-8")))
        return answers.pop(0)
    monkeypatch.setattr(boundary_cli, "call_claude", call)
    return seen


def test_rules_are_loaded_during_the_run_and_gone_from_the_diff(tmp_path, monkeypatch):
    (tmp_path / "CLAUDE.md").write_text("base\n", encoding="utf-8")
    seen = fake(monkeypatch, [CallResult("done", 1)])
    boundary_cli.work(TASK, "rules", Workspace(tmp_path), "sonnet", "")
    assert seen[0][2].startswith("base\n\n## How to use")
    assert (tmp_path / "CLAUDE.md").read_text(encoding="utf-8") == "base\n"


def test_check_resumes_the_session_and_counts_both_steps(tmp_path, monkeypatch):
    (tmp_path / "CLAUDE.md").write_text("base\n", encoding="utf-8")
    seen = fake(monkeypatch, [CallResult("first", 1, 2, context_peak=9, list_cost_usd=0.2, tool_calls=[{"name": "Read"}]),
                              CallResult("second", 3, 1, context_peak=5, list_cost_usd=0.3)])
    result = boundary_cli.work(TASK, "check", Workspace(tmp_path), "sonnet", "")
    assert seen[0][0] == "Do it" and seen[1][1] == ["--resume", seen[0][1][1]]
    assert (result.text, result.seconds, result.turns, result.context_peak, result.list_cost_usd) == ("second", 4, 3, 9, 0.3)
    assert len(result.tool_calls) == 1


def test_graph_agent_gets_the_tools_and_the_explanation(tmp_path, monkeypatch):
    (tmp_path / "CLAUDE.md").write_text("base\n", encoding="utf-8")
    seen = {}

    def call(prompt, *, cwd, tools, mcp_config, **_):
        seen.update(tools=tools, mcp=mcp_config, rules=(cwd / "CLAUDE.md").read_text(encoding="utf-8"))
        return CallResult("done", 1)
    monkeypatch.setattr(boundary_cli, "call_claude", call)
    boundary_cli.work(TASK, "graph", Workspace(tmp_path), "sonnet", "")
    assert "mcp__graph__search" in seen["tools"] and seen["mcp"].name == "mcp.json"
    assert "## The knowledge graph" in seen["rules"]
    boundary_cli.work(TASK, "grep", Workspace(tmp_path), "sonnet", "")
    assert seen["mcp"] is None and not any(t.startswith("mcp__") for t in seen["tools"])
