#!/usr/bin/env python3
"""Smoke test for the research graph toolkit.

Runs against a throwaway temp database (never touches graph.db) and exercises the
core contract: init, add-node, dedup, add-edge, check, neighbors, export. Prints a
PASS/FAIL line per step and exits non-zero if anything fails.

    python3 .rg/selftest.py
"""

import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rg  # noqa: E402

_failures = 0


def check(label, condition):
    global _failures
    status = "PASS" if condition else "FAIL"
    if not condition:
        _failures += 1
    print("  [%s] %s" % (status, label))


def main():
    tmpdir = tempfile.mkdtemp(prefix="rg_selftest_")
    db_path = os.path.join(tmpdir, "graph.db")
    print("self-test (temp db: %s)" % db_path)

    g = rg.Graph(db_path)
    g.init_schema()
    check("init creates schema", g.check_schema_version() == rg.SCHEMA_VERSION)

    a = g.add_node("hypothesis", "Try approach Alpha on the dataset",
                   body="Use method X to reduce error", status="refuted",
                   confidence=0.8, tags=["alpha"])
    check("add-node returns id", a["id"].startswith("rg_"))
    check("add-node is new", a["already_exists"] is False)

    # Same meaning, different punctuation/case/spacing -> must dedup.
    dup = g.add_node("hypothesis", "try   APPROACH Alpha, on the dataset!!!",
                     body="use method X to reduce error.")
    check("duplicate returns already_exists", dup["already_exists"] is True)
    check("duplicate maps to same id", dup["id"] == a["id"])
    check("duplicate preserves recorded status", dup["status"] == "refuted")

    b = g.add_node("finding", "Method X overflows on large inputs",
                   status="confirmed", confidence=0.9)
    check("second distinct node created", b["id"] != a["id"])

    # Confidence must stay within 0..1.
    try:
        g.add_node("note", "bad confidence", confidence=5.0)
        rejected = False
    except rg.RGError:
        rejected = True
    check("out-of-range confidence is rejected", rejected)

    e1 = g.add_edge(b["id"], a["id"], "contradicts", note="overflow refutes alpha")
    check("add-edge creates edge", e1["created"] is True)
    e2 = g.add_edge(b["id"], a["id"], "contradicts")
    check("add-edge is idempotent", e2["created"] is False)

    hits = g.check("alpha approach dataset method")
    check("check finds the similar node", any(h["id"] == a["id"] for h in hits))

    nb = g.neighbors(b["id"], depth=1)
    check("neighbors returns the linked node",
          any(n["id"] == a["id"] for n in nb["neighbors"]))

    pth = g.path(a["id"], b["id"])
    check("path connects the two nodes", pth["found"] and pth["length"] == 1)

    exported = g.export()
    blob = json.dumps(exported)               # must be JSON-serializable
    reparsed = json.loads(blob)
    check("export yields valid JSON", isinstance(reparsed, dict))
    check("export contains both nodes", len(reparsed["nodes"]) == 2)
    check("export contains the edge", len(reparsed["edges"]) == 1)

    # -- edit (alias of update): keeps id/content_hash stable, changes a field --
    edited = g.update_node(a["id"], body="A revised body for alpha")
    check("edit keeps id stable", edited["id"] == a["id"])
    check("edit keeps content_hash stable", edited["content_hash"] == a["content_hash"])
    check("edit changes the field", edited["body"] == "A revised body for alpha")
    check("edit-node aliases update-node",
          rg.HANDLERS.get("edit-node") is rg.HANDLERS.get("update-node"))

    # -- soft delete: flips status, stays in get/export, gone from discovery --
    d = g.delete_node(b["id"])
    check("soft delete reports deleted", d["deleted"] is True and d["hard"] is False)
    check("soft delete sets status", g.get_node(b["id"])["status"] == "deleted")
    check("soft-deleted node still in get", g.get_node(b["id"]) is not None)
    check("soft-deleted node still in export",
          any(n["id"] == b["id"] for n in g.export()["nodes"]))
    check("soft-deleted node hidden from check",
          all(h["id"] != b["id"] for h in g.check("overflows large inputs")))
    check("soft-deleted node hidden from search",
          all(h["id"] != b["id"] for h in g.search("overflows large inputs")))
    check("soft-deleted node hidden from default list",
          all(n["id"] != b["id"] for n in g.list_nodes()))
    check("explicit status=deleted lists the soft-deleted node",
          any(n["id"] == b["id"] for n in g.list_nodes(status="deleted")))

    # -- soft delete is idempotent (no-op, no error) --
    d2 = g.delete_node(b["id"])
    check("soft delete is idempotent", d2["deleted"] is True
          and g.get_node(b["id"])["status"] == "deleted")

    # -- stats excludes soft-deleted from headline but keeps the bucket (b still deleted) --
    s = g.stats()
    check("stats headline excludes deleted", s["nodes"] == 1)        # only `a` is live
    check("stats by_status still surfaces deleted bucket",
          s["by_status"].get("deleted") == 1)

    # -- undelete restores the prior status and clears stash metadata --
    r = g.undelete_node(b["id"])
    check("undelete restores prior status", r["status"] == "confirmed")
    check("undelete clears deleted_at metadata", "deleted_at" not in (r.get("metadata") or {}))
    check("undelete clears deleted_from_status metadata",
          "deleted_from_status" not in (r.get("metadata") or {}))
    check("undeleted node visible in list again",
          any(n["id"] == b["id"] for n in g.list_nodes()))

    # -- undelete of a live node is a no-op --
    r2 = g.undelete_node(b["id"])
    check("undelete of a live node is a no-op", r2["status"] == "confirmed")

    # -- hard delete removes the node and cascades its edges --
    before_edges = len(g.export()["edges"])
    hd = g.delete_node(b["id"], hard=True)
    check("hard delete reports hard", hd["hard"] is True)
    check("hard-deleted node is gone from get", g.get_node(b["id"]) is None)
    check("hard delete cascaded its edge(s)", len(g.export()["edges"]) < before_edges)

    # -- list filters: exact tag match (no substring) and confidence range --
    # Live set at this point: a (conf 0.8, tags ["alpha"]); b was hard-deleted.
    t1 = g.add_node("note", "Filterable beta node", confidence=0.4, tags=["beta", "io"])
    t2 = g.add_node("note", "Filterable gamma node", confidence=0.95, tags=["gamma"])
    check("list --tag matches the exact tag",
          [n["id"] for n in g.list_nodes(tag="beta")] == [t1["id"]])
    check("list --tag does not substring-match", g.list_nodes(tag="bet") == [])
    check("list --min-confidence keeps only high scores",
          [n["id"] for n in g.list_nodes(min_confidence=0.9)] == [t2["id"]])
    check("list --max-confidence keeps only low scores",
          [n["id"] for n in g.list_nodes(max_confidence=0.5)] == [t1["id"]])
    check("list confidence range is inclusive on both ends",
          [n["id"] for n in g.list_nodes(min_confidence=0.7, max_confidence=0.85)]
          == [a["id"]])

    g.close()
    print("")
    if _failures:
        print("SELFTEST FAILED: %d check(s) failed" % _failures)
        return 1
    print("SELFTEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
