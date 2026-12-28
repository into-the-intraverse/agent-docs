from race.boundary_base import TEAM_WORDS, of_team, claude_md, commit_slot, history_files, without_section


def test_history_holds_only_what_was_closed_before_the_snapshot_and_each_once():
    old = {"number": 1, "closed": "2026-10-14T23:00:00Z", "text": "# Nerf: Axe!\nbody"}
    new = {"number": 2, "closed": "2026-10-15T01:00:00Z", "text": "# Later\nbody"}
    assert history_files([old, old, new], "2026-10-15") == {"2026/1-nerf-axe.md": "# Nerf: Axe!\nbody"}


def test_always_loaded_files_are_imported():
    assert "@code/CLAUDE.md" in claude_md("personal") and "@" not in claude_md("cdda")


def test_diff_shows_edits_and_new_files_and_is_cut(tmp_path):
    (tmp_path / "a.txt").write_text("one\n")
    space = commit_slot(tmp_path)
    (tmp_path / "a.txt").write_text("two\n")
    (tmp_path / "b.txt").write_text("new\n")
    text = space.diff()
    assert "-one" in text and "+two" in text and "+new" in text
    assert "[cut," in space.diff(limit=20)
    space.reset()
    assert space.diff() == ""


def test_one_section_is_removed_with_its_subsections():
    text = "# T\n\n## A\na\n\n## Memory\nm\n### Sub\ns\n\n## B\nb\n"
    assert without_section(text, "Memory") == "# T\n\n## A\na\n\n## B\nb\n"
    assert without_section("## Memory\nm\n", "Memory") == ""


def test_the_variant_without_the_wiki_does_not_mention_it():
    assert "`wiki/`" in claude_md("personal")
    assert "wiki" not in claude_md("personal", wiki=False) and "`docs/`" in claude_md("personal", wiki=False)


def test_team_base_keeps_files_about_its_products():
    words = TEAM_WORDS["posthog"]
    assert of_team("history/2024/1-add-surveys-tab.md", "x", words)
    assert of_team("a.md", "# New feature flag type\n", words)
    assert not of_team("a.md", "# Billing\n\n\n\nalso for experiments", words)
    assert of_team("a.md", "# Billing\n\n\n\nsurvey, survey and flags of feature_flags", words)
