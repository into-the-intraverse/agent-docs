#!/usr/bin/env python3
"""Research graph CLI over SQLite — a domain-neutral store for iterative research.

The graph records ideas/results as nodes and their relations as edges so an agent can
avoid repeating already-tested approaches. Every subcommand accepts ``--json`` for a
stable machine-readable contract; with ``--json`` even errors print valid JSON.

The database lives next to this script (``graph.db``), so the CLI works from any cwd.
Standard library only (sqlite3, argparse, json, hashlib, re, ...).
"""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import unicodedata

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(SCRIPT_DIR, "graph.db")
SCHEMA_PATH = os.path.join(SCRIPT_DIR, "schema.sql")
SCHEMA_VERSION = 1

NODE_TYPES = ("hypothesis", "finding", "dead_end", "question", "artifact", "note")
STATUSES = ("open", "confirmed", "refuted", "inconclusive", "abandoned", "deleted")
EDGE_KINDS = (
    "derived_from", "contradicts", "supports", "refines", "duplicate_of",
    "blocks", "depends_on", "related_to", "answers",
)


class RGError(Exception):
    """A user-facing error (bad input, missing node, ...)."""


# --------------------------------------------------------------------------- #
# Helpers: connection, hashing, serialization
# --------------------------------------------------------------------------- #
def connect(db_path=DB_PATH):
    """Open a connection with the durability/concurrency pragmas applied."""
    conn = sqlite3.connect(db_path, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA synchronous = NORMAL")
    return conn


def now_ms():
    return int(time.time() * 1000)


def _normalize(text):
    """Normalize text for hashing: NFC, lowercase, punctuation -> space, collapse."""
    # NFC so canonically-equal unicode (e.g. composed vs decomposed accents) dedups.
    text = unicodedata.normalize("NFC", text or "").lower()
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text, flags=re.UNICODE).strip()
    return text


def content_hash(node_type, title, body):
    """sha256 over the normalized meaning of a node (type + title + body)."""
    norm = " ".join(_normalize(p) for p in (node_type, title, body) if p)
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def new_id(node_type, title, body):
    return "rg_" + content_hash(node_type, title, body)[:12]


def _validate_confidence(confidence):
    """Confidence is a subjective 0..1 score; reject out-of-range values early."""
    if confidence is not None and not (0.0 <= confidence <= 1.0):
        raise RGError("confidence must be between 0 and 1 (got %s)" % confidence)


def _json_or_none(value):
    if value is None:
        return None
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return value


def serialize_node(row):
    """Turn a nodes row into a JSON-friendly dict (parsing tags/metadata)."""
    d = dict(row)
    d["tags"] = _json_or_none(d.get("tags")) or []
    d["metadata"] = _json_or_none(d.get("metadata")) or {}
    return d


def serialize_edge(row):
    d = dict(row)
    d["metadata"] = _json_or_none(d.get("metadata")) or {}
    return d


def _fts_query(text):
    """Build a permissive FTS5 OR-query of quoted prefix terms from free text."""
    tokens = [t for t in re.findall(r"\w+", (text or "").lower(), flags=re.UNICODE)
              if len(t) >= 2]
    if not tokens:
        return None
    # Quote each token (phrase) and allow prefix matching; OR for broad recall.
    return " OR ".join('"%s"*' % t for t in tokens)


# --------------------------------------------------------------------------- #
# Graph: all data access lives here so the server can reuse it
# --------------------------------------------------------------------------- #
class Graph:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        self.conn = connect(db_path)

    def close(self):
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    # -- schema -----------------------------------------------------------
    def init_schema(self):
        """Apply schema.sql idempotently and record schema metadata."""
        with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
            self.conn.executescript(fh.read())
        ts = str(now_ms())
        self.conn.execute(
            "INSERT OR IGNORE INTO meta(key, value) VALUES ('created_at', ?)", (ts,))
        self.conn.execute(
            "INSERT INTO meta(key, value) VALUES ('schema_version', ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (str(SCHEMA_VERSION),))
        self.conn.commit()

    def check_schema_version(self):
        """Return stored schema version, or None if the DB is uninitialized.

        Hook for future soft migrations: compare against SCHEMA_VERSION and upgrade.
        """
        try:
            row = self.conn.execute(
                "SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
        except sqlite3.OperationalError:
            return None
        return int(row["value"]) if row else None

    def _require_initialized(self):
        if self.check_schema_version() is None:
            raise RGError("graph is not initialized; run: python3 rg.py init")

    # -- nodes ------------------------------------------------------------
    def add_node(self, node_type, title, body=None, outcome=None, status="open",
                 confidence=None, tags=None, metadata=None):
        self._require_initialized()
        if not node_type or not title:
            raise RGError("add-node requires --type and --title")
        _validate_confidence(confidence)
        node_id = new_id(node_type, title, body)
        chash = content_hash(node_type, title, body)
        ts = now_ms()
        tags_json = json.dumps(tags or [], ensure_ascii=False)
        meta_json = json.dumps(metadata or {}, ensure_ascii=False)
        try:
            with self.conn:
                self.conn.execute(
                    "INSERT INTO nodes(id, type, title, body, outcome, status, "
                    "confidence, tags, metadata, content_hash, created_at, updated_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (node_id, node_type, title, body, outcome, status, confidence,
                     tags_json, meta_json, chash, ts, ts))
        except sqlite3.IntegrityError:
            existing = self.get_node(chash_or_id=chash, by_hash=True)
            if existing is None:
                raise
            existing["already_exists"] = True
            return existing
        node = self.get_node(node_id)
        node["already_exists"] = False
        return node

    def update_node(self, node_id, **fields):
        self._require_initialized()
        node = self.get_node(node_id)
        if node is None:
            raise RGError("no such node: %s" % node_id)
        _validate_confidence(fields.get("confidence"))
        sets, params = [], []
        for col in ("title", "body", "outcome", "status", "confidence"):
            val = fields.get(col)
            if val is None:
                continue
            # Never blank the NOT NULL-intended fields with an empty string.
            if col in ("title", "status") and isinstance(val, str) and not val.strip():
                continue
            sets.append("%s = ?" % col)
            params.append(val)
        if fields.get("tags") is not None:
            sets.append("tags = ?")
            params.append(json.dumps(fields["tags"], ensure_ascii=False))
        if fields.get("metadata") is not None:
            sets.append("metadata = ?")
            params.append(json.dumps(fields["metadata"], ensure_ascii=False))
        if not sets:
            raise RGError("update-node: nothing to update")
        sets.append("updated_at = ?")
        params.append(now_ms())
        params.append(node_id)
        with self.conn:
            self.conn.execute(
                "UPDATE nodes SET %s WHERE id = ?" % ", ".join(sets), params)
        return self.get_node(node_id)

    def delete_node(self, node_id, hard=False):
        """Soft-delete (status='deleted', recoverable) by default; hard removes the row.

        Soft delete is the append-only-friendly default: the node and its edges stay in the
        DB and in get/export, just hidden from discovery (check/search/list/stats). A hard
        delete physically removes the row; edges cascade (ON DELETE CASCADE). Soft-deleting
        an already-deleted node is a successful no-op.
        """
        self._require_initialized()
        node = self.get_node(node_id)
        if node is None:
            raise RGError("no such node: %s" % node_id)
        if hard:
            with self.conn:
                self.conn.execute("DELETE FROM nodes WHERE id = ?", (node_id,))
            return {"id": node_id, "deleted": True, "hard": True}
        if node["status"] == "deleted":
            node["deleted"] = True            # already soft-deleted: no-op
            node["hard"] = False
            return node
        meta = dict(node.get("metadata") or {})
        meta["deleted_from_status"] = node["status"]
        meta["deleted_at"] = now_ms()
        with self.conn:
            self.conn.execute(
                "UPDATE nodes SET status = 'deleted', metadata = ?, updated_at = ? "
                "WHERE id = ?",
                (json.dumps(meta, ensure_ascii=False), now_ms(), node_id))
        result = self.get_node(node_id)
        result["deleted"] = True
        result["hard"] = False
        return result

    def undelete_node(self, node_id):
        """Reverse a soft delete: restore the prior status (default 'open'). No-op if live."""
        self._require_initialized()
        node = self.get_node(node_id)
        if node is None:
            raise RGError("no such node: %s" % node_id)
        if node["status"] != "deleted":
            return node                        # not deleted: no-op
        meta = dict(node.get("metadata") or {})
        restored = meta.pop("deleted_from_status", None) or "open"
        meta.pop("deleted_at", None)
        with self.conn:
            self.conn.execute(
                "UPDATE nodes SET status = ?, metadata = ?, updated_at = ? WHERE id = ?",
                (restored, json.dumps(meta, ensure_ascii=False), now_ms(), node_id))
        return self.get_node(node_id)

    def get_node(self, chash_or_id, by_hash=False):
        col = "content_hash" if by_hash else "id"
        row = self.conn.execute(
            "SELECT * FROM nodes WHERE %s = ?" % col, (chash_or_id,)).fetchone()
        return serialize_node(row) if row else None

    def get_with_neighbors(self, node_id):
        node = self.get_node(node_id)
        if node is None:
            raise RGError("no such node: %s" % node_id)
        outgoing = [serialize_edge(r) for r in self.conn.execute(
            "SELECT e.*, n.title AS target_title, n.type AS target_type, "
            "n.status AS target_status FROM edges e JOIN nodes n ON n.id = e.target "
            "WHERE e.source = ? ORDER BY e.created_at", (node_id,)).fetchall()]
        incoming = [serialize_edge(r) for r in self.conn.execute(
            "SELECT e.*, n.title AS source_title, n.type AS source_type, "
            "n.status AS source_status FROM edges e JOIN nodes n ON n.id = e.source "
            "WHERE e.target = ? ORDER BY e.created_at", (node_id,)).fetchall()]
        node["outgoing"] = outgoing
        node["incoming"] = incoming
        return node

    # -- edges ------------------------------------------------------------
    def add_edge(self, source, target, kind, note=None, metadata=None):
        self._require_initialized()
        if not kind:
            raise RGError("add-edge requires --kind")
        if self.get_node(source) is None:
            raise RGError("source node does not exist: %s" % source)
        if self.get_node(target) is None:
            raise RGError("target node does not exist: %s" % target)
        meta_json = json.dumps(metadata or {}, ensure_ascii=False)
        with self.conn:
            cur = self.conn.execute(
                "INSERT OR IGNORE INTO edges(source, target, kind, note, metadata, "
                "created_at) VALUES (?,?,?,?,?,?)",
                (source, target, kind, note, meta_json, now_ms()))
            created = cur.rowcount > 0
        return {"source": source, "target": target, "kind": kind,
                "created": created, "already_exists": not created}

    # -- search -----------------------------------------------------------
    def check(self, text, node_type=None, limit=5):
        self._require_initialized()
        return self._fts_search(text, node_type=node_type, status=None, limit=limit)

    def search(self, text, node_type=None, status=None, limit=20):
        self._require_initialized()
        if _fts_query(text) is None:
            # No usable terms: fall back to a filtered recent listing.
            return self.list_nodes(node_type=node_type, status=status,
                                   limit=limit, sort="recent")
        return self._fts_search(text, node_type=node_type, status=status, limit=limit)

    def _fts_search(self, text, node_type, status, limit):
        query = _fts_query(text)
        if query is None:
            return []
        sql = ("SELECT n.id, n.type, n.title, n.status, n.outcome, n.confidence, "
               "bm25(nodes_fts) AS score FROM nodes_fts "
               "JOIN nodes n ON n.id = nodes_fts.node_id WHERE nodes_fts MATCH ?")
        params = [query]
        if node_type:
            sql += " AND n.type = ?"
            params.append(node_type)
        if status:
            sql += " AND n.status = ?"
            params.append(status)
        else:
            sql += " AND n.status != 'deleted'"
        sql += " ORDER BY score LIMIT ?"
        params.append(limit)
        rows = self.conn.execute(sql, params).fetchall()
        return [{"id": r["id"], "type": r["type"], "title": r["title"],
                 "status": r["status"], "outcome": r["outcome"],
                 "confidence": r["confidence"], "score": round(r["score"], 4)}
                for r in rows]

    def list_nodes(self, node_type=None, status=None, limit=20, sort="recent",
                   tag=None, min_confidence=None, max_confidence=None):
        self._require_initialized()
        _validate_confidence(min_confidence)
        _validate_confidence(max_confidence)
        sql = "SELECT * FROM nodes"
        clauses, params = [], []
        if node_type:
            clauses.append("type = ?")
            params.append(node_type)
        if status:
            clauses.append("status = ?")
            params.append(status)
        else:
            clauses.append("status != 'deleted'")
        if tag is not None:
            # tags is a JSON array; match an exact tag (nodes with NULL conf-only
            # tags or no tags simply don't satisfy the EXISTS).
            clauses.append("tags IS NOT NULL AND EXISTS "
                           "(SELECT 1 FROM json_each(nodes.tags) WHERE value = ?)")
            params.append(tag)
        if min_confidence is not None:
            clauses.append("confidence >= ?")
            params.append(min_confidence)
        if max_confidence is not None:
            clauses.append("confidence <= ?")
            params.append(max_confidence)
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        if sort == "confidence":
            # `confidence IS NULL` first sorts NULLs last on every SQLite version.
            sql += " ORDER BY confidence IS NULL, confidence DESC, updated_at DESC"
        else:
            sql += " ORDER BY updated_at DESC"
        sql += " LIMIT ?"
        params.append(limit)
        return [serialize_node(r) for r in self.conn.execute(sql, params).fetchall()]

    # -- traversal --------------------------------------------------------
    def _adjacency(self, kind=None):
        """Undirected adjacency map id -> list of (neighbor_id, kind, direction)."""
        sql = "SELECT source, target, kind FROM edges"
        params = []
        if kind:
            sql += " WHERE kind = ?"
            params.append(kind)
        adj = {}
        for r in self.conn.execute(sql, params).fetchall():
            adj.setdefault(r["source"], []).append((r["target"], r["kind"], "out"))
            adj.setdefault(r["target"], []).append((r["source"], r["kind"], "in"))
        return adj

    def neighbors(self, node_id, depth=1, kind=None):
        self._require_initialized()
        if self.get_node(node_id) is None:
            raise RGError("no such node: %s" % node_id)
        adj = self._adjacency(kind=kind)
        seen = {node_id: 0}
        frontier = [node_id]
        edges_used = []
        for dist in range(1, depth + 1):
            nxt = []
            for nid in frontier:
                for (nbr, ek, direction) in adj.get(nid, []):
                    if nbr not in seen:
                        seen[nbr] = dist
                        nxt.append(nbr)
                    edges_used.append({"from": nid, "to": nbr, "kind": ek,
                                       "direction": direction})
            frontier = nxt
            if not frontier:
                break
        result = []
        for nid, dist in seen.items():
            if nid == node_id:
                continue
            n = self.get_node(nid)
            result.append({"id": n["id"], "type": n["type"], "title": n["title"],
                           "status": n["status"], "outcome": n["outcome"],
                           "distance": dist})
        result.sort(key=lambda x: (x["distance"], x["id"]))
        # De-duplicate the edge list (BFS may visit an edge from both ends).
        uniq, keyset = [], set()
        for e in edges_used:
            key = tuple(sorted((e["from"], e["to"]))) + (e["kind"],)
            if key not in keyset:
                keyset.add(key)
                uniq.append(e)
        return {"root": node_id, "depth": depth, "neighbors": result, "edges": uniq}

    def path(self, source, target, kind=None):
        self._require_initialized()
        if self.get_node(source) is None:
            raise RGError("no such node: %s" % source)
        if self.get_node(target) is None:
            raise RGError("no such node: %s" % target)
        if source == target:
            return {"found": True, "length": 0, "nodes": [source], "steps": []}
        adj = self._adjacency(kind=kind)
        prev = {source: (None, None, None)}
        queue = [source]
        while queue:
            cur = queue.pop(0)
            if cur == target:
                break
            for (nbr, ek, direction) in adj.get(cur, []):
                if nbr not in prev:
                    prev[nbr] = (cur, ek, direction)
                    queue.append(nbr)
        if target not in prev:
            return {"found": False, "length": None, "nodes": [], "steps": []}
        nodes, steps = [], []
        cur = target
        while cur is not None:
            nodes.append(cur)
            p, ek, direction = prev[cur]
            if p is not None:
                steps.append({"from": p, "to": cur, "kind": ek, "direction": direction})
            cur = p
        nodes.reverse()
        steps.reverse()
        return {"found": True, "length": len(steps), "nodes": nodes, "steps": steps}

    # -- aggregates / export ---------------------------------------------
    def stats(self):
        self._require_initialized()
        by_type = {r["type"]: r["c"] for r in self.conn.execute(
            "SELECT type, COUNT(*) c FROM nodes GROUP BY type").fetchall()}
        by_status = {r["status"]: r["c"] for r in self.conn.execute(
            "SELECT status, COUNT(*) c FROM nodes GROUP BY status").fetchall()}
        by_kind = {r["kind"]: r["c"] for r in self.conn.execute(
            "SELECT kind, COUNT(*) c FROM edges GROUP BY kind").fetchall()}
        total_nodes = self.conn.execute(
            "SELECT COUNT(*) c FROM nodes WHERE status != 'deleted'").fetchone()["c"]
        total_edges = self.conn.execute("SELECT COUNT(*) c FROM edges").fetchone()["c"]
        last = self.conn.execute(
            "SELECT MAX(updated_at) m FROM nodes").fetchone()["m"]
        return {"nodes": total_nodes, "edges": total_edges,
                "by_type": by_type, "by_status": by_status, "by_kind": by_kind,
                "last_updated_ms": last,
                "last_updated_iso": _iso(last) if last else None,
                "schema_version": self.check_schema_version()}

    def export(self):
        nodes = [serialize_node(r) for r in self.conn.execute(
            "SELECT * FROM nodes ORDER BY created_at").fetchall()]
        edges = [serialize_edge(r) for r in self.conn.execute(
            "SELECT * FROM edges ORDER BY created_at").fetchall()]
        meta = {r["key"]: r["value"] for r in self.conn.execute(
            "SELECT key, value FROM meta").fetchall()}
        return {"nodes": nodes, "edges": edges, "meta": meta}

    def export_dot(self):
        data = self.export()
        lines = ["digraph research {", '  rankdir=LR;',
                 '  node [shape=box, style=rounded];']
        for n in data["nodes"]:
            label = (n["title"] or "").replace('"', "'")
            lines.append('  "%s" [label="%s\\n(%s/%s)"];'
                         % (n["id"], label, n["type"], n["status"]))
        for e in data["edges"]:
            lines.append('  "%s" -> "%s" [label="%s"];'
                         % (e["source"], e["target"], e["kind"]))
        lines.append("}")
        return "\n".join(lines)


def _iso(ms):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ms / 1000.0))


# --------------------------------------------------------------------------- #
# Output helpers
# --------------------------------------------------------------------------- #
def emit(args, payload, human_fn):
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        human_fn(payload)


def _fmt_node_line(n):
    conf = "" if n.get("confidence") is None else " conf=%.2f" % n["confidence"]
    return "%s  [%s/%s]%s  %s" % (n["id"], n["type"], n["status"], conf, n["title"])


# --------------------------------------------------------------------------- #
# Command handlers
# --------------------------------------------------------------------------- #
def cmd_init(args, g):
    g.init_schema()
    emit(args, {"status": "ok", "db": DB_PATH, "schema_version": SCHEMA_VERSION},
         lambda p: print("Initialized research graph at %s (schema v%d)"
                         % (p["db"], p["schema_version"])))


def _parse_tags(raw):
    if not raw:
        return []
    return [t.strip() for t in raw.split(",") if t.strip()]


def _parse_meta(raw):
    if not raw:
        return {}
    try:
        obj = json.loads(raw)
    except ValueError as exc:
        raise RGError("--meta must be valid JSON: %s" % exc)
    if not isinstance(obj, dict):
        raise RGError("--meta must be a JSON object")
    return obj


def cmd_add_node(args, g):
    node = g.add_node(args.type, args.title, body=args.body, outcome=args.outcome,
                      status=args.status, confidence=args.confidence,
                      tags=_parse_tags(args.tags), metadata=_parse_meta(args.meta))

    def human(n):
        if n.get("already_exists"):
            print("ALREADY EXISTS: %s" % n["id"])
            print("  status=%s  confidence=%s" % (n["status"], n.get("confidence")))
            if n.get("outcome"):
                print("  outcome: %s" % n["outcome"])
            print("  (not creating a duplicate — reuse this recorded result)")
        else:
            print("Created %s" % n["id"])
    emit(args, node, human)


def cmd_update_node(args, g):
    node = g.update_node(args.id, title=args.title, body=args.body,
                         outcome=args.outcome, status=args.status,
                         confidence=args.confidence,
                         tags=_parse_tags(args.tags) if args.tags is not None else None,
                         metadata=_parse_meta(args.meta) if args.meta is not None else None)
    emit(args, node, lambda n: print("Updated %s" % n["id"]))


def cmd_delete_node(args, g):
    res = g.delete_node(args.id, hard=args.hard)

    def human(r):
        if r.get("hard"):
            print("Hard-deleted %s (removed for good; its edges were cascaded)" % r["id"])
        else:
            print("Soft-deleted %s (hidden from discovery; undelete-node restores it)"
                  % r["id"])
    emit(args, res, human)


def cmd_undelete_node(args, g):
    node = g.undelete_node(args.id)
    emit(args, node, lambda n: print("Restored %s (status=%s)" % (n["id"], n["status"])))


def cmd_add_edge(args, g):
    res = g.add_edge(args.from_id, args.to_id, args.kind, note=args.note)

    def human(r):
        verb = "Created" if r["created"] else "Already existed"
        print("%s edge: %s -[%s]-> %s" % (verb, r["source"], r["kind"], r["target"]))
    emit(args, res, human)


def cmd_check(args, g):
    hits = g.check(args.text, node_type=args.type, limit=args.limit)

    def human(rows):
        if not rows:
            print("No similar nodes found — looks new. Proceed, then record the result.")
            return
        print("Found %d similar node(s) — review before repeating work:" % len(rows))
        for r in rows:
            print("  " + _fmt_node_line(r))
            if r.get("outcome"):
                print("      outcome: %s" % r["outcome"])
    emit(args, hits, human)


def cmd_search(args, g):
    rows = g.search(args.text, node_type=args.type, status=args.status, limit=args.limit)
    emit(args, rows, lambda rs: (print("No matches.") if not rs else
         [print(_fmt_node_line(r)) for r in rs]) and None)


def cmd_get(args, g):
    node = g.get_with_neighbors(args.id)

    def human(n):
        print(_fmt_node_line(n))
        if n.get("body"):
            print("\nbody:\n  %s" % n["body"])
        if n.get("outcome"):
            print("\noutcome:\n  %s" % n["outcome"])
        if n.get("tags"):
            print("\ntags: %s" % ", ".join(n["tags"]))
        if n["outgoing"]:
            print("\noutgoing:")
            for e in n["outgoing"]:
                print("  -[%s]-> %s  %s" % (e["kind"], e["target"], e["target_title"]))
        if n["incoming"]:
            print("\nincoming:")
            for e in n["incoming"]:
                print("  <-[%s]- %s  %s" % (e["kind"], e["source"], e["source_title"]))
    emit(args, node, human)


def cmd_neighbors(args, g):
    res = g.neighbors(args.id, depth=args.depth, kind=args.kind)

    def human(r):
        print("Neighbors of %s (depth %d):" % (r["root"], r["depth"]))
        if not r["neighbors"]:
            print("  (none)")
        for n in r["neighbors"]:
            print("  [d%d] %s  [%s/%s]  %s"
                  % (n["distance"], n["id"], n["type"], n["status"], n["title"]))
    emit(args, res, human)


def cmd_list(args, g):
    rows = g.list_nodes(node_type=args.type, status=args.status,
                        limit=args.limit, sort=args.sort, tag=args.tag,
                        min_confidence=args.min_confidence,
                        max_confidence=args.max_confidence)
    emit(args, rows, lambda rs: (print("(empty)") if not rs else
         [print(_fmt_node_line(r)) for r in rs]) and None)


def cmd_stats(args, g):
    s = g.stats()

    def human(p):
        print("nodes: %d   edges: %d" % (p["nodes"], p["edges"]))
        print("by type:    " + (", ".join("%s=%d" % (k, v)
              for k, v in sorted(p["by_type"].items())) or "-"))
        print("by status:  " + (", ".join("%s=%d" % (k, v)
              for k, v in sorted(p["by_status"].items())) or "-"))
        print("by kind:    " + (", ".join("%s=%d" % (k, v)
              for k, v in sorted(p["by_kind"].items())) or "-"))
        print("last update: %s" % (p["last_updated_iso"] or "-"))
    emit(args, s, human)


def cmd_path(args, g):
    res = g.path(args.from_id, args.to_id, kind=args.kind)

    def human(r):
        if not r["found"]:
            print("No path between the nodes.")
            return
        print("Path (length %d):" % r["length"])
        print("  " + "  ->  ".join(r["nodes"]))
    emit(args, res, human)


def cmd_export(args, g):
    if args.dot:
        print(g.export_dot())
        return
    # export defaults to JSON regardless of --json, but honor --json too.
    print(json.dumps(g.export(), ensure_ascii=False, indent=2))


def cmd_serve(args):
    server_path = os.path.join(SCRIPT_DIR, "server.py")
    if not os.path.exists(server_path):
        raise RGError("server.py not found next to rg.py")
    cmd = [sys.executable, server_path, "--port", str(args.port)]
    if args.no_browser:
        cmd.append("--no-browser")
    try:
        subprocess.call(cmd)
    except KeyboardInterrupt:
        pass


# --------------------------------------------------------------------------- #
# Argument parsing
# --------------------------------------------------------------------------- #
class _JsonAwareParser(argparse.ArgumentParser):
    """ArgumentParser that honors the --json error contract for usage errors.

    Subparsers created via add_subparsers inherit this class, so bad/missing
    arguments anywhere emit a valid JSON error when --json was requested.
    """

    def error(self, message):
        if "--json" in sys.argv[1:]:
            sys.stdout.write(json.dumps({"error": message}, ensure_ascii=False) + "\n")
            sys.exit(1)
        super().error(message)


def build_parser():
    # --json is accepted both before the subcommand (top-level) and after it
    # (subparser). The subparser default is SUPPRESS so an absent flag there never
    # overwrites a leading --json captured by the top-level parser.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                        help="emit machine-readable JSON")

    parser = _JsonAwareParser(
        prog="rg.py", description="Local research graph for iterative research.")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", parents=[common], help="create/upgrade the database")

    p = sub.add_parser("add-node", parents=[common], help="record a node")
    p.add_argument("--type", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--body")
    p.add_argument("--outcome")
    p.add_argument("--status", default="open")
    p.add_argument("--confidence", type=float)
    p.add_argument("--tags", help="comma-separated")
    p.add_argument("--meta", help="JSON object")

    p = sub.add_parser("update-node", parents=[common], help="update a node")
    p.add_argument("id")
    p.add_argument("--title")
    p.add_argument("--body")
    p.add_argument("--outcome")
    p.add_argument("--status")
    p.add_argument("--confidence", type=float)
    p.add_argument("--tags", help="comma-separated")
    p.add_argument("--meta", help="JSON object")

    p = sub.add_parser("edit-node", parents=[common],
                       help="edit a node's content (alias of update-node)")
    p.add_argument("id")
    p.add_argument("--title")
    p.add_argument("--body")
    p.add_argument("--outcome")
    p.add_argument("--status")
    p.add_argument("--confidence", type=float)
    p.add_argument("--tags", help="comma-separated")
    p.add_argument("--meta", help="JSON object")

    p = sub.add_parser("delete-node", parents=[common],
                       help="soft-delete a node (--hard removes it for good)")
    p.add_argument("id")
    p.add_argument("--hard", action="store_true",
                   help="physically delete the node and cascade its edges")

    p = sub.add_parser("undelete-node", parents=[common],
                       help="restore a soft-deleted node")
    p.add_argument("id")

    p = sub.add_parser("add-edge", parents=[common], help="link two nodes")
    p.add_argument("--from", dest="from_id", required=True)
    p.add_argument("--to", dest="to_id", required=True)
    p.add_argument("--kind", required=True)
    p.add_argument("--note")

    p = sub.add_parser("check", parents=[common],
                       help="find similar prior nodes BEFORE doing new work")
    p.add_argument("text")
    p.add_argument("--type")
    p.add_argument("--limit", type=int, default=5)

    p = sub.add_parser("search", parents=[common], help="full-text search the graph")
    p.add_argument("text")
    p.add_argument("--type")
    p.add_argument("--status")
    p.add_argument("--limit", type=int, default=20)

    p = sub.add_parser("get", parents=[common], help="show a node and its edges")
    p.add_argument("id")

    p = sub.add_parser("neighbors", parents=[common], help="BFS around a node")
    p.add_argument("id")
    p.add_argument("--depth", type=int, default=1)
    p.add_argument("--kind")

    p = sub.add_parser("list", parents=[common], help="list nodes")
    p.add_argument("--type")
    p.add_argument("--status")
    p.add_argument("--tag", help="only nodes carrying this exact tag")
    p.add_argument("--min-confidence", dest="min_confidence", type=float,
                   help="only nodes with confidence >= this (0..1)")
    p.add_argument("--max-confidence", dest="max_confidence", type=float,
                   help="only nodes with confidence <= this (0..1)")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--sort", choices=["recent", "confidence"], default="recent")

    sub.add_parser("stats", parents=[common], help="counters and last-updated")

    p = sub.add_parser("path", parents=[common], help="shortest path between two nodes")
    p.add_argument("--from", dest="from_id", required=True)
    p.add_argument("--to", dest="to_id", required=True)
    p.add_argument("--kind")

    p = sub.add_parser("export", parents=[common], help="dump the whole graph")
    p.add_argument("--dot", action="store_true", help="Graphviz DOT instead of JSON")

    p = sub.add_parser("serve", parents=[common], help="launch the web visualization")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--no-browser", action="store_true")

    return parser


# serve is handled separately in main(): it spawns server.py and needs no connection.
HANDLERS = {
    "init": cmd_init, "add-node": cmd_add_node, "update-node": cmd_update_node,
    "edit-node": cmd_update_node, "add-edge": cmd_add_edge, "check": cmd_check,
    "search": cmd_search, "get": cmd_get, "neighbors": cmd_neighbors, "list": cmd_list,
    "stats": cmd_stats, "path": cmd_path, "export": cmd_export,
    "delete-node": cmd_delete_node, "undelete-node": cmd_undelete_node,
}


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "serve":
            cmd_serve(args)
            return 0
        with Graph() as g:               # one connection per invocation, always closed
            HANDLERS[args.command](args, g)
        return 0
    except (RGError, sqlite3.Error, ValueError) as exc:
        if getattr(args, "json", False):
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        else:
            print("error: %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
