"""Append-only JSONL file that survives an interrupted run."""
import json
import threading
from pathlib import Path


class JsonlLog:
    def __init__(self, path: Path):
        self._path = Path(path)
        self._lock = threading.Lock()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if self._path.exists():
            data = self._path.read_bytes()
            whole = data[:data.rfind(b"\n") + 1]
            if whole != data:
                self._path.write_bytes(whole)

    def rows(self) -> list[dict]:
        if not self._path.exists():
            return []
        return [json.loads(line) for line in self._path.read_text(encoding="utf-8").split("\n") if line]

    def append(self, row: dict) -> None:
        with self._lock, self._path.open("a", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
