from collections import Counter

from race.question_sampler import sample


def test_sample_has_spec_quotas(questions):
    s = sample(questions, 20261223)
    assert Counter(q.type for q in s.main) == {
        "basic": 12, "semantic": 10, "intra_document_reasoning": 3, "project_related": 4,
        "constrained": 3, "conflicting_info": 3, "completeness": 1, "miscellaneous": 1,
        "info_not_found": 3,
    }
    assert len(s.pilot) == 10
    assert not {q.id for q in s.main} & {q.id for q in s.pilot}


def test_sample_is_reproducible(questions):
    a, b = sample(questions, 20261223), sample(questions, 20261223)
    assert [q.id for q in a.main + a.pilot] == [q.id for q in b.main + b.pilot]


def test_large_sample_contains_the_small_one(questions):
    s = sample(questions, 20261223)
    assert Counter(q.type for q in s.large) == {
        "basic": 36, "semantic": 30, "intra_document_reasoning": 10, "project_related": 12,
        "constrained": 8, "conflicting_info": 8, "completeness": 4, "miscellaneous": 4,
        "info_not_found": 8,
    }
    ids = {q.id for q in s.large}
    assert len(ids) == 120 and {q.id for q in s.main} <= ids and not ids & {q.id for q in s.pilot}
