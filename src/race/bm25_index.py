"""BM25 search on SQLite FTS5 (k1=1.2, b=0.75, same as OpenSearch defaults)."""
import re
import sqlite3
from collections.abc import Iterable
from pathlib import Path

from race.archive import Doc


class Bm25Index:
    def __init__(self, path: Path):
        self._db = sqlite3.connect(path)
        self._db.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS docs USING fts5(id UNINDEXED, text, tokenize='unicode61')")

    def add(self, docs: Iterable[Doc]) -> None:
        with self._db:
            self._db.executemany("INSERT INTO docs VALUES (?, ?)", ((d.id, d.text) for d in docs))

    def count(self) -> int:
        return self._db.execute("SELECT count(*) FROM docs").fetchone()[0]

    def search(self, text: str, limit: int) -> list[str]:
        words = dict.fromkeys(re.findall(r"[^\W_]+", text.lower()))
        if not words:
            return []
        query = " OR ".join(f'"{w}"' for w in words)
        rows = self._db.execute(
            "SELECT id FROM docs WHERE docs MATCH ? ORDER BY bm25(docs) LIMIT ?", (query, limit))
        return [r[0] for r in rows]
