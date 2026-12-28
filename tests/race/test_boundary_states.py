import pytest

from race.boundary_states import apply_state, to_snapshot
from race.workspace import Workspace


@pytest.fixture
def space(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "old.md").write_bytes(b"# Old\r\nuse A\n")
    (source / "new.md").write_bytes(b"use B\n")
    return Workspace.create(tmp_path / "slot", {"history": source})


def test_state_is_not_part_of_the_diff_and_can_be_undone(space):
    apply_state(space, [{"file": "history/new.md", "delete": True},
                        {"file": "history/old.md", "find": "# Old", "replace": "> Outdated\n\n# Old"}])
    assert not (space.root / "history/new.md").exists()
    assert (space.root / "history/old.md").read_bytes() == b"> Outdated\n\n# Old\r\nuse A\n"
    assert space.diff() == ""
    (space.root / "answer.txt").write_text("x")
    assert "answer.txt" in space.diff() and "old.md" not in space.diff()
    to_snapshot(space)
    assert (space.root / "history/new.md").read_bytes() == b"use B\n"
    assert (space.root / "history/old.md").read_bytes() == b"# Old\r\nuse A\n"
    assert not (space.root / "answer.txt").exists()


def test_ambiguous_text_and_foreign_paths_are_refused(space):
    with pytest.raises(ValueError, match="occurs 2 times"):
        apply_state(space, [{"file": "history/old.md", "find": "\n", "replace": "x"}])
    with pytest.raises(ValueError, match="outside"):
        apply_state(space, [{"file": "../source/new.md", "delete": True}])
