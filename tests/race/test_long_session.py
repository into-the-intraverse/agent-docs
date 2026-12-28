import json

from race.long_session import copy_session, session_file


def test_copied_session_points_to_the_new_folder(tmp_path):
    old, new = tmp_path / "old", tmp_path / "new"
    source, copy = tmp_path / "s.jsonl", tmp_path / "x" / "s.jsonl"
    source.write_text(json.dumps({"cwd": str(old), "file": str(old / "a.cs"), "posix": old.as_posix()}) + "\n")
    copy_session(source, copy, old, new)
    assert json.loads(copy.read_text()) == {"cwd": str(new), "file": str(new / "a.cs"), "posix": new.as_posix()}


def test_session_folder_is_named_like_claude_does(tmp_path):
    name = session_file(tmp_path / "a_b.c", "id").parent.name
    assert name.endswith("a-b-c") and ":" not in name
