"""Choose the documents of a base and write them to disk."""
from pathlib import Path

from race.archive import iter_docs
from race.bm25_index import Bm25Index
from race.question import Question

HITS_FOR_UNANSWERABLE = 3
SEARCH_DEPTH = 30


def choose_docs(asked: list[Question], pilot: list[Question], index: Bm25Index, total: int = 100,
                keep: list[str] = ()) -> list[str]:
    """`keep` holds the documents of a smaller base that this one grows from."""
    questions = asked + pilot
    chosen = dict.fromkeys([*keep, *(d for q in questions for d in q.doc_ids)])
    for q in questions:
        if q.type == "info_not_found":
            chosen.update(dict.fromkeys(index.search(q.text, HITS_FOR_UNANSWERABLE)))
    if len(chosen) > total:
        raise ValueError(f"required documents: {len(chosen)}, base size: {total}")
    queues = [iter(index.search(q.text, SEARCH_DEPTH)) for q in asked]
    while len(chosen) < total:
        before = len(chosen)
        for queue in queues:
            if len(chosen) == total:
                break
            extra = next((d for d in queue if d not in chosen), None)
            if extra:
                chosen[extra] = None
        if len(chosen) == before:
            raise ValueError("not enough similar documents")
    return list(chosen)


def write_base(ids: list[str], zip_path: Path, out_dir: Path) -> int:
    wanted, size = set(ids), 0
    for doc in iter_docs(zip_path):
        if doc.id in wanted:
            target = out_dir / doc.source / doc.name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(doc.text, encoding="utf-8", newline="\n")
            wanted.discard(doc.id)
            size += len(doc.text)
    if wanted:
        raise ValueError(f"not in archive: {sorted(wanted)}")
    return size
