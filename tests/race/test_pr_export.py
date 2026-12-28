from race.pr_export import to_markdown


def test_template_hints_and_bots_are_dropped_and_people_kept():
    pr = {"number": 7, "title": "Nerf axe", "state": "CLOSED", "closedAt": "2026-01-02T00:00:00Z",
          "body": "<!-- hint\nmore --> Too strong", "labels": {"nodes": []},
          "comments": {"nodes": [
              {"body": "beep", "createdAt": "2026-01-01T00:00:00Z", "author": {"__typename": "Bot"}},
              {"body": "ghost", "createdAt": "2026-01-01T00:00:00Z", "author": None},
              {"body": "We tried it", "createdAt": "2026-01-01T00:00:00Z", "author": {"__typename": "User"}}]}}
    text = to_markdown(pr)
    assert "hint" not in text and "beep" not in text and "ghost" not in text
    assert "Too strong" in text and "We tried it" in text and "closed 2026-01-02" in text
