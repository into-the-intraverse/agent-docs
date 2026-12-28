"""Build the research graph from a base, with the same batches and model as the wiki."""
import shutil
import sqlite3
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from race.claude_call import call_claude
from race.jsonl_log import JsonlLog
from race.wiki_builder import BATCH, MODEL, new_files

SOURCE = Path("data/graph_src").resolve()
PROMPTS = Path("prompts").resolve()
TOOLS = ["Read", "Write", "Edit", "Grep", "Glob", "Bash"]
LINK_BATCH = 60


def _query(work: Path, sql: str) -> list[tuple]:
    db = sqlite3.connect(work / ".rg/graph.db")
    try:
        return db.execute(sql).fetchall()
    finally:
        db.close()


def _counts(work: Path) -> dict:
    return {table: _query(work, f"SELECT count(*) FROM {table}")[0][0] for table in ("nodes", "edges")}


def weakly_linked(work: Path) -> list[str]:
    return [f"{node}  {title}" for node, title in _query(work, """
        SELECT n.id, n.title FROM nodes n LEFT JOIN edges e ON n.id IN (e.source, e.target)
        GROUP BY n.id HAVING count(e.id) <= 1 ORDER BY n.title""")]


def build_graph(base_dir: Path, work: Path, log: JsonlLog, batches: int | None = None) -> None:
    """Resumable: finished steps are read from the log. `batches` limits how many ingest steps run."""
    if not (work / ".rg/graph.db").exists():
        work.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, SOURCE / "scripts/install.py", "--project", work], check=True,
                       capture_output=True)
        (work / "CLAUDE.md").unlink()
        shutil.copy(Path(__file__).with_name("graph_load.py"), work)
        shutil.copytree(base_dir, work / "raw")
    done = {row["step"] for row in log.rows()}

    def step(name: str, prompt: str) -> None:
        if name in done:
            return
        result = call_claude(prompt, model=MODEL, cwd=work, tools=TOOLS, timeout=3600)
        if result.timed_out:
            raise RuntimeError(f"{name}: timed out")
        log.append({"step": name, **asdict(result), **_counts(work)})
        shutil.copy(work / ".rg/graph.db", work / ".rg/last_good.db")
        print(name, _counts(work), f"{result.seconds:.0f}s ${result.list_cost_usd:.2f}", flush=True)

    files = new_files(base_dir, None)
    chunks = [files[i:i + BATCH] for i in range(0, len(files), BATCH)]
    for number, chunk in enumerate(chunks[:batches]):
        step(f"ingest-{number}", (PROMPTS / "graph_ingest.txt").read_text(encoding="utf-8").format(
            files="\n".join(chunk)))
    if batches is not None:
        return
    plan = work / ".rg/link_plan.txt"
    if not plan.exists():
        plan.write_text("\n".join(weakly_linked(work)), encoding="utf-8")
    weak = plan.read_text(encoding="utf-8").splitlines()
    for number, start in enumerate(range(0, len(weak), LINK_BATCH)):
        step(f"link-{number}", (PROMPTS / "graph_link.txt").read_text(encoding="utf-8").format(
            nodes="\n".join(weak[start:start + LINK_BATCH])))
