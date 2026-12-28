import pytest

from race.archive import Doc
from race.base_builder import choose_docs
from race.bm25_index import Bm25Index
from race.question_sampler import sample


@pytest.fixture
def index(tmp_path, questions):
    index = Bm25Index(tmp_path / "i.db")
    gold = [Doc(d, "jira", d, q.text) for q in questions for d in q.doc_ids]
    noise = [Doc(f"noise_{q.id}_{n}", "slack", "n", q.text + " alpha" * n) for q in questions for n in range(5)]
    index.add(gold + noise)
    return index


def test_choose_docs_contains_all_gold_and_is_exact_size(questions, index):
    s = sample(questions, 1)
    ids = choose_docs(s.main, s.pilot, index, total=100)
    assert len(ids) == len(set(ids)) == 100
    assert {d for q in s.main + s.pilot for d in q.doc_ids} <= set(ids)


def test_choose_docs_covers_unanswerable_questions(questions, index):
    s = sample(questions, 1)
    ids = choose_docs(s.main, s.pilot, index, total=100)
    for q in s.main + s.pilot:
        if q.type == "info_not_found":
            assert set(index.search(q.text, 3)) <= set(ids)


def test_choose_docs_refuses_when_gold_does_not_fit(questions, index):
    with pytest.raises(ValueError):
        s = sample(questions, 1)
        choose_docs(s.main, s.pilot, index, total=20)


def test_grown_base_keeps_every_old_document(questions, index):
    s = sample(questions, 1)
    old = choose_docs(s.main, s.pilot, index, total=100)
    ids = choose_docs(s.large, s.pilot, index, total=400, keep=old)
    assert ids[:100] == old and len(set(ids)) == 400
    assert {d for q in s.large for d in q.doc_ids} <= set(ids)
