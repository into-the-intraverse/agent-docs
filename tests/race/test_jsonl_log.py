from race.jsonl_log import JsonlLog


def test_rows_survive_reopen(tmp_path):
    JsonlLog(tmp_path / "a.jsonl").append({"x": "да"})
    assert JsonlLog(tmp_path / "a.jsonl").rows() == [{"x": "да"}]


def test_half_written_last_line_is_dropped(tmp_path):
    path = tmp_path / "a.jsonl"
    path.write_text('{"x": 1}\n{"x": 2', encoding="utf-8")
    log = JsonlLog(path)
    assert log.rows() == [{"x": 1}]
    log.append({"x": 3})
    assert JsonlLog(path).rows() == [{"x": 1}, {"x": 3}]
