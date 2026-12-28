import pytest

from race.arms import load_arms, question_block
from race.question import Question

Q = Question("q1", "basic", "How big is {x} \"limit\"?", ["dsid_" + "a" * 32], "GOLD-ANSWER", ["GOLD-FACT"])


@pytest.fixture
def arms(tmp_path):
    base = tmp_path / "base_s" / "jira"
    base.mkdir(parents=True)
    for n in range(12):
        (base / f"dsid_{n:032x}__doc.txt").write_text(f"limit document {n}", encoding="utf-8")
    return load_arms(tmp_path)


def test_arms(arms):
    assert [a.name for a in arms] == ["wiki", "haiku", "bm25", "grep", "wiki_raw", "graph"]


def test_question_block_is_identical_across_arms(arms):
    assert all(a.make_prompt(Q).endswith(question_block(Q)) for a in arms)
    assert Q.text in question_block(Q)


def test_no_arm_prompt_leaks_gold(arms):
    for arm in arms:
        seen = arm.make_prompt(Q) + (arm.system_append or "")
        assert "GOLD" not in seen and Q.doc_ids[0] not in seen and Q.type not in seen.split()


def test_bm25_gets_ten_whole_documents(arms):
    assert arms[2].make_prompt(Q).count("--- Document ") == 10
    assert arms[2].tools == []


def test_no_arm_can_write_or_browse(arms):
    allowed = {"Read", "Grep", "Glob"}
    assert all(t in allowed or t.startswith(("mcp__haiku-rag__", "mcp__graph__")) for a in arms for t in a.tools)


def test_only_the_source_rule_differs_between_wiki_arms(arms):
    plain, linked = arms[0].system_append, arms[4].system_append
    assert "Do not search `raw/`" in plain and "source_ids" not in plain
    assert "Do not search `raw/`" not in linked and "Do not touch `raw/`" not in linked
    assert "source_ids" in linked and "Compiled from atoms" in linked
    assert arms[4].cwd != arms[0].cwd and arms[4].tools == arms[0].tools


def test_large_arms_never_touch_the_small_base(tmp_path):
    (tmp_path / "base_l" / "jira").mkdir(parents=True)
    (tmp_path / "base_l" / "jira" / f"dsid_{1:032x}__doc.txt").write_text("limit LARGE", encoding="utf-8")
    large = {a.name: a for a in load_arms(tmp_path, "l")}
    assert large["wiki"].cwd == tmp_path / "arms_l" / "wiki"
    assert large["wiki_raw"].cwd == tmp_path / "arms_l" / "wiki_raw"
    assert large["grep"].cwd == tmp_path / "base_l"
    assert large["haiku"].mcp_config == tmp_path / "arms_l" / "haiku/mcp.json"
    assert "limit LARGE" in large["bm25"].make_prompt(Q)


def test_graph_arm_reads_only_and_follows_sources(tmp_path):
    (tmp_path / "base_l").mkdir()
    arm = {a.name: a for a in load_arms(tmp_path, "l")}["graph"]
    assert arm.cwd == tmp_path / "arms_l" / "graph"
    assert arm.mcp_config == tmp_path / "arms_l" / "graph_db/mcp.json"
    assert {t for t in arm.tools if t.startswith("mcp__graph__")} == {
        f"mcp__graph__{n}" for n in ("search", "get", "neighbors", "path")}
    assert "raw/" in arm.system_append
