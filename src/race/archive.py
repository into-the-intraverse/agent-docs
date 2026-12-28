"""Read documents from the benchmark's all_documents.zip."""
import re
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

ID = re.compile(r"dsid_[0-9a-f]{32}")


@dataclass(frozen=True)
class Doc:
    id: str
    source: str
    name: str
    text: str


def iter_docs(zip_path: Path) -> Iterator[Doc]:
    with zipfile.ZipFile(zip_path) as archive:
        for info in archive.infolist():
            path = info.filename
            found = ID.search(path)
            if info.is_dir() or not found:
                continue
            parts = path.split("/")
            source = parts[1] if parts[0] in ("all_documents", "sources") else parts[0]
            yield Doc(found.group(), source, parts[-1], archive.read(info).decode("utf-8"))
