"""The ways to search the same knowledge."""
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from race.archive import ID, Doc
from race.bm25_index import Bm25Index
from race.question import Question

PROMPTS = Path(__file__).parents[2] / "prompts"
QUERY_SKILL = Path("data/plugin/atomic-wiki-0.7.1/skills/query/SKILL.md")
FILE_TOOLS = ["Read", "Grep", "Glob"]
HAIKU_TOOLS = [f"mcp__haiku-rag__{name}" for name in (
    "search_documents", "get_document", "get_document_outline", "get_document_section", "list_documents",
    "execute_code")]
GRAPH_TOOLS = [f"mcp__graph__{name}" for name in ("search", "get", "neighbors", "path")]
BM25_DOCS = 10


@dataclass(frozen=True)
class Arm:
    name: str
    cwd: Path | None
    tools: list[str]
    system_append: str | None
    mcp_config: Path | None
    make_prompt: Callable[[Question], str]


def _prompt(name: str) -> str:
    return (PROMPTS / name).read_text(encoding="utf-8")


def _skill_body(path: Path) -> str:
    return re.sub(r"\A---\n.*?\n---\n", "", path.read_text(encoding="utf-8"), flags=re.S).strip()


def _skill_with_sources() -> str:
    """The query skill with only its ban on raw/ replaced by following the links down to it."""
    skill = _skill_body(QUERY_SKILL)
    intro = " Do not touch `raw/` unless explicitly asked."
    ban = re.search(r"^- \*\*Do not search `raw/`\.\*\*.*$", skill, re.M).group()
    if intro not in skill:
        raise ValueError("the query skill changed: its raw/ rule is not where expected")
    return skill.replace(intro, "").replace(ban, _prompt("wiki_raw_rule.txt").strip())


def question_block(question: Question) -> str:
    return _prompt("answer.txt").replace("{question}", question.text)


def _bm25_prompt(base: Path) -> Callable[[Question], str]:
    files = {ID.search(p.name).group(): p for p in sorted(base.rglob("*.txt"))}
    texts = {doc_id: path.read_text(encoding="utf-8") for doc_id, path in files.items()}

    def make(question: Question) -> str:
        index = Bm25Index(":memory:")
        index.add(Doc(doc_id, "", "", text) for doc_id, text in texts.items())
        documents = "\n\n".join(
            f"--- Document {n} (ID: {doc_id}) ---\n{texts[doc_id]}"
            for n, doc_id in enumerate(index.search(question.text, BM25_DOCS), 1))
        return _prompt("arm_bm25.txt").replace("{documents}", documents) + question_block(question)
    return make


def load_arms(data: Path, size: str = "s") -> list[Arm]:
    base, arms = data / f"base_{size}", data / ("arms" if size == "s" else f"arms_{size}")
    empty = arms / "empty"
    empty.mkdir(parents=True, exist_ok=True)
    haiku_skill = PROMPTS / "haiku_skill.md"
    return [
        Arm("wiki", arms / "wiki", FILE_TOOLS,
            _prompt("arm_wiki.txt").replace("{skill}", _skill_body(QUERY_SKILL)), None, question_block),
        Arm("haiku", empty, HAIKU_TOOLS,
            _prompt("arm_haiku.txt").replace("{skill}", _skill_body(haiku_skill)), arms / "haiku/mcp.json",
            question_block),
        Arm("bm25", empty, [], None, None, _bm25_prompt(base)),
        Arm("grep", base, FILE_TOOLS, _prompt("arm_grep.txt"), None, question_block),
        Arm("wiki_raw", arms / "wiki_raw", FILE_TOOLS,
            _prompt("arm_wiki.txt").replace("`atoms/`.", "`atoms/`, `raw/`.").replace("{skill}", _skill_with_sources()),
            None, question_block),
        Arm("graph", arms / "graph", [*FILE_TOOLS, *GRAPH_TOOLS], _prompt("arm_graph.txt"),
            arms / "graph_db/mcp.json", question_block),
    ]
