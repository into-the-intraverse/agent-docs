import re

from race.boundary_graph import CHARS, FILES, belongs, groups

WORDS = re.compile("survey", re.I)


def test_only_recent_pull_requests_and_named_documents_belong():
    assert belongs("history/2026/1-x.md", "# Fix survey\n", WORDS)
    assert not belongs("history/2025/1-survey.md", "# Fix survey\n", WORDS)
    assert not belongs("site/contents/a.md", "# A\n\n\n\nsurvey survey survey", WORDS)


def test_groups_keep_every_file_and_respect_both_limits():
    sizes = [(str(n), 10) for n in range(FILES + 1)] + [("big", CHARS * 2), ("last", 5)]
    result = groups(sizes)
    assert [name for g in result for name in g] == [name for name, _ in sizes]
    assert [len(g) for g in result] == [FILES, 1, 1, 1]
