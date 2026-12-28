from race.wiki_builder import new_files


def test_only_new_documents_are_ingested(tmp_path):
    for base, names in (("s", "ab"), ("l", "abcd")):
        for name in names:
            target = tmp_path / base / "jira" / f"{name}.txt"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(name)
    assert new_files(tmp_path / "l", tmp_path / "s") == ["raw/jira/c.txt", "raw/jira/d.txt"]
    assert new_files(tmp_path / "s", None) == ["raw/jira/a.txt", "raw/jira/b.txt"]


def test_other_file_types_can_be_ingested(tmp_path):
    for name in ("a.md", "b.txt"):
        (tmp_path / name).write_text(name)
    assert new_files(tmp_path, None, "*.md") == ["raw/a.md"]
