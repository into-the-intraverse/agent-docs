#!/usr/bin/env python3
"""Installer for the research-graph skill.

Deploys the working toolkit into a target project's ``.rg/`` directory, initializes the
database, wires usage instructions into the project's ``CLAUDE.md`` (between marker
comments), and gitignores the graph data while keeping the tool code under version
control. Safe to run repeatedly — it never destroys an existing database and never
duplicates the CLAUDE.md block.

    python3 research-graph/scripts/install.py [--project <path>]

Standard library only; uses python3 for every spawned command.
"""

import argparse
import os
import shutil
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
ASSETS_DIR = os.path.join(SKILL_DIR, "assets")
RG_ASSETS = os.path.join(ASSETS_DIR, "rg")

RG_BEGIN = "<!-- RG:BEGIN -->"
RG_END = "<!-- RG:END -->"

GITIGNORE_HEADER = "# Research graph data — drop these lines to version the graph itself"
GITIGNORE_LINES = [".rg/graph.db", ".rg/graph.db-*"]


def copy_toolkit(project_root):
    """Copy assets/rg/* into <project>/.rg, overwriting tool code but not graph.db."""
    rg_dir = os.path.join(project_root, ".rg")
    # dirs_exist_ok keeps an existing graph.db (not present in the source) intact while
    # refreshing the tool files.
    shutil.copytree(RG_ASSETS, rg_dir, dirs_exist_ok=True)
    return rg_dir


def init_database(rg_dir):
    """Run `python3 .rg/rg.py init` (idempotent)."""
    subprocess.run([sys.executable, os.path.join(rg_dir, "rg.py"), "init"], check=True)


def copy_instructions(rg_dir):
    """Place the full agent reference at .rg/INSTRUCTIONS.md (progressive disclosure)."""
    src = os.path.join(ASSETS_DIR, "AGENTS_INSTRUCTIONS.md")
    shutil.copyfile(src, os.path.join(rg_dir, "INSTRUCTIONS.md"))


def update_claude_md(project_root):
    """Insert/replace the RG block in CLAUDE.md between the marker comments."""
    with open(os.path.join(ASSETS_DIR, "CLAUDE_GRAPH_SECTION.md"), encoding="utf-8") as fh:
        section = fh.read().strip()
    block = "%s\n%s\n%s" % (RG_BEGIN, section, RG_END)

    claude_path = os.path.join(project_root, "CLAUDE.md")
    if not os.path.exists(claude_path):
        content = "# Project guidance for Claude Code\n\n" + block + "\n"
        action = "created"
    else:
        with open(claude_path, encoding="utf-8") as fh:
            text = fh.read()
        if RG_BEGIN in text and RG_END in text:
            pre = text[:text.index(RG_BEGIN)]
            post = text[text.index(RG_END) + len(RG_END):]
            content = pre + block + post
            action = "updated"
        else:
            content = text.rstrip() + "\n\n" + block + "\n"
            action = "appended"
    with open(claude_path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return action


def update_gitignore(project_root):
    """Append the graph-data ignore lines once (idempotent)."""
    path = os.path.join(project_root, ".gitignore")
    existing = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            existing = fh.read()
    present = set(existing.splitlines())
    missing = [ln for ln in GITIGNORE_LINES if ln not in present]
    if not missing:
        return False
    addition = ""
    if existing and not existing.endswith("\n"):
        addition += "\n"
    addition += "\n" + GITIGNORE_HEADER + "\n" + "\n".join(missing) + "\n"
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(addition)
    return True


def print_summary(project_root, rg_dir, claude_action, gitignore_changed):
    rel = os.path.relpath(rg_dir, project_root)
    print("")
    print("Research graph installed.")
    print("  toolkit:      %s/" % rel)
    print("  database:     %s/graph.db" % rel)
    print("  CLAUDE.md:    %s (RG block)" % claude_action)
    print("  .gitignore:   %s" % ("added graph-data lines" if gitignore_changed
                                   else "already configured"))
    print("")
    print("Use it:")
    print("  python3 .rg/rg.py stats")
    print('  python3 .rg/rg.py check "an idea in a sentence"   # before new work')
    print('  python3 .rg/rg.py add-node --type hypothesis --title "…" \\')
    print('      --outcome "…" --status refuted --confidence <0-1>   # after work')
    print("  python3 .rg/server.py                              # visualization")
    print("")
    print("  Verify:    python3 .rg/selftest.py")
    print("  Reference: %s/INSTRUCTIONS.md" % rel)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Install the research graph into a project.")
    parser.add_argument("--project", default=os.getcwd(),
                        help="target project root (default: current directory)")
    args = parser.parse_args(argv)

    project_root = os.path.abspath(args.project)
    if not os.path.isdir(project_root):
        print("error: project path is not a directory: %s" % project_root, file=sys.stderr)
        return 1
    if os.path.abspath(RG_ASSETS) == os.path.abspath(os.path.join(project_root, ".rg")):
        print("error: refusing to install onto the skill's own assets", file=sys.stderr)
        return 1

    rg_dir = copy_toolkit(project_root)
    init_database(rg_dir)
    copy_instructions(rg_dir)
    claude_action = update_claude_md(project_root)
    gitignore_changed = update_gitignore(project_root)
    print_summary(project_root, rg_dir, claude_action, gitignore_changed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
