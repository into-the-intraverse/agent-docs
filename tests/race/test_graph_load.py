import json
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]


@pytest.fixture
def load(tmp_path):
    shutil.copytree(ROOT / "data/graph_src/assets/rg", tmp_path / ".rg")
    subprocess.run([sys.executable, tmp_path / ".rg/rg.py", "init"], check=True, capture_output=True)
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw/a.txt").write_text("x")

    def run(batch):
        (tmp_path / "b.json").write_text(json.dumps(batch), encoding="utf-8")
        done = subprocess.run([sys.executable, ROOT / "src/race/graph_load.py", "b.json"], cwd=tmp_path,
                              capture_output=True, text=True, encoding="utf-8")
        db = sqlite3.connect(tmp_path / ".rg/graph.db")
        return done, db.execute("SELECT count(*) FROM nodes").fetchone()[0], db.execute(
            "SELECT count(*) FROM edges").fetchone()[0]
    return run


def node(ref, **extra):
    return {"ref": ref, "type": "finding", "title": f"claim {ref}", "sources": ["raw/a.txt"], **extra}


def test_loads_nodes_and_edges_by_local_name(load):
    done, nodes, edges = load({"nodes": [node("a"), node("b", body="ёж")],
                               "edges": [{"from": "a", "to": "b", "kind": "depends_on"}]})
    assert done.returncode == 0, done.stderr
    assert (nodes, edges) == (2, 1)


def test_links_to_a_node_from_an_earlier_batch(load):
    done, *_ = load({"nodes": [node("a")]})
    old = json.loads(done.stdout)["ids"]["a"]
    done, nodes, edges = load({"nodes": [node("b")], "edges": [{"from": "b", "to": old, "kind": "refines"}]})
    assert (nodes, edges) == (2, 1)


def test_bad_batch_changes_nothing_and_names_every_problem(load):
    done, nodes, edges = load({"nodes": [node("a"), node("b", sources=["raw/missing.txt"])],
                               "edges": [{"from": "a", "to": "nope", "kind": "refines"}]})
    assert done.returncode == 1 and (nodes, edges) == (0, 0)
    assert "raw/missing.txt" in done.stdout and "nope" in done.stdout
