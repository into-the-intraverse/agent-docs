from race.archive import Doc
from race.bm25_index import Bm25Index


def test_search_survives_fts_syntax(tmp_path):
    index = Bm25Index(tmp_path / "i.db")
    index.add([Doc("d1", "jira", "a", "unrelated words"), Doc("d2", "jira", "b", "what is x and y z")])
    assert index.search('what "is" -x AND y: (z*', 5)[0] == "d2"


def test_search_with_no_words_finds_nothing(tmp_path):
    index = Bm25Index(tmp_path / "i.db")
    index.add([Doc("d1", "jira", "a", "text")])
    assert index.search('"-:', 5) == []
