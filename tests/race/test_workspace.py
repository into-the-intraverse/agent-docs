from race.workspace import Workspace


def make(tmp_path):
    code = tmp_path / "code"
    (code / "a").mkdir(parents=True)
    (code / "a/x.cs").write_text("one\ntwo\n", encoding="utf-8")
    return Workspace.create(tmp_path / "slot", {"": code})


def test_changes_lists_new_and_edited_files(tmp_path):
    space = make(tmp_path)
    (space.root / "a/x.cs").write_text("one\nTWO — да\n", encoding="utf-8")
    (space.root / "new dir").mkdir()
    (space.root / "new dir/y.md").write_text("hello\n", encoding="utf-8")
    changed, added = space.changes()
    assert changed == {"a/x.cs": "one\nTWO — да\n", "new dir/y.md": "hello\n"}
    assert added == {"a/x.cs": "TWO — да", "new dir/y.md": "hello"}


def test_reset_restores_everything(tmp_path):
    space = make(tmp_path)
    (space.root / "a/x.cs").unlink()
    (space.root / "z").mkdir()
    (space.root / "z/y.md").write_text("hello", encoding="utf-8")
    assert space.changes()[0] == {"z/y.md": "hello"}, "a deleted file has no new text"
    space.reset()
    assert (space.root / "a/x.cs").read_text(encoding="utf-8") == "one\ntwo\n"
    assert not (space.root / "z").exists()


def test_parts_are_placed_in_subfolders(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/r.md").write_text("rule", encoding="utf-8")
    space = Workspace.create(tmp_path / "slot", {"docs": tmp_path / "docs"})
    assert (space.root / "docs/r.md").exists() and space.changes() == ({}, {})
