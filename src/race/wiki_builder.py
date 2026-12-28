"""Build the LLM wiki from a base with the atomic-wiki plugin."""
import json
import os
import re
import shutil
import subprocess
from dataclasses import asdict
from pathlib import Path

from race.claude_call import CallResult, call_claude
from race.jsonl_log import JsonlLog

PLUGIN = Path("data/plugin/atomic-wiki-0.7.1").resolve()
PROMPTS = Path("prompts").resolve()
TOOLS = ["Read", "Write", "Edit", "Grep", "Glob", "Bash", "Skill"]
MODEL = "sonnet"
BATCH = 10
AUTHOR = ["-c", "user.name=race", "-c", "user.email=1394349+into-the-intraverse@users.noreply.github.com"]
INIT = r'''
set -e
git init -q -b master
for d in atoms wiki raw; do mkdir -p "$d"; done
cp "$PLUGIN/templates/atom.md" atoms/_template.md
cp "$PLUGIN/templates/wiki-page.md" wiki/_template.md
printf 'index.md\nlint-report.md\n' > .gitignore
bash "$PLUGIN/scripts/install-versionbump-hook.sh"
'''


def _git_bash() -> str:
    """Python on Windows would start WSL's System32 bash for a plain "bash"."""
    for folder in os.environ["PATH"].split(os.pathsep):
        candidate = Path(folder) / "bash.exe"
        if candidate.exists() and not re.search("system32|windowsapps", folder, re.I):
            return str(candidate)
    raise RuntimeError("Git Bash is not on PATH")


def _bash(script: str, cwd: Path, plugin: Path) -> str:
    done = subprocess.run([_git_bash(), "-c", f'PLUGIN="{plugin.as_posix()}"\n{script}'], cwd=cwd,
                          capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        raise RuntimeError(done.stdout + done.stderr)
    return done.stdout


def _commit(work: Path, message: str) -> None:
    git = ["git", *AUTHOR]
    subprocess.run([*git, "add", "-A"], cwd=work, check=True, capture_output=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=work).returncode:
        done = subprocess.run([*git, "commit", "-qm", message], cwd=work, capture_output=True, text=True)
        if done.returncode:
            print("COMMIT REFUSED", done.stdout, done.stderr)


def _counts(work: Path) -> dict:
    return {k: sum(not p.name.startswith("_") for p in (work / k).rglob("*.md")) for k in ("atoms", "wiki")}


def _debt(work: Path, plugin: Path) -> str:
    return _bash('bash "$PLUGIN/scripts/debt.sh"', work, plugin).strip()


def new_files(base_dir: Path, grown_from: Path | None, pattern: str = "*.txt") -> list[str]:
    old = {p.name for p in grown_from.rglob(pattern)} if grown_from else set()
    return sorted((Path("raw") / p.relative_to(base_dir)).as_posix()
                  for p in base_dir.rglob(pattern) if p.name not in old)


def build_wiki(base_dir: Path, work: Path, log: JsonlLog, batches: int | None = None,
               grown_from: Path | None = None, *, plugin: Path = PLUGIN, prompts: str = "wiki",
               pattern: str = "*.txt") -> None:
    """Resumable: finished steps are read from the log. `batches` limits how many ingest steps run.
    With `grown_from`, `work` already holds the wiki of that smaller base and only new documents are added.
    `prompts` is the prefix of the prompt files."""
    done = {row["step"] for row in log.rows()}

    def step(name: str, prompt: str) -> CallResult:
        result = call_claude(prompt, model=MODEL, cwd=work, tools=TOOLS, plugin_dir=plugin, timeout=3600)
        if result.timed_out:
            raise RuntimeError(f"{name}: timed out")
        log.append({"step": name, **asdict(result), **_counts(work)})
        _commit(work, name)
        print(name, _counts(work), f"{result.seconds:.0f}s ${result.list_cost_usd:.2f}", flush=True)
        return result

    if not (work / ".git").exists():
        work.mkdir(parents=True, exist_ok=True)
        _bash(INIT, work, plugin)
        shutil.copytree(base_dir, work / "raw", dirs_exist_ok=True)
        _commit(work, "init")
    files = new_files(base_dir, grown_from, pattern)
    if not all((work / f).exists() for f in files):
        shutil.copytree(base_dir, work / "raw", dirs_exist_ok=True)
        _commit(work, "add documents")
    branches_file = work / ".git/branches.json"
    if not branches_file.exists():
        text = step("branches", (PROMPTS / f"{prompts}_branches.txt").read_text(encoding="utf-8")).text
        branches_file.write_text(json.dumps(json.loads(re.search(r"\{.*\}", text, re.S).group())))
    branches = json.loads(branches_file.read_text())
    listing = "\n".join(f"  - {slug}: {about}" for slug, about in branches.items())

    chunks = [files[i:i + BATCH] for i in range(0, len(files), BATCH)]
    for number, chunk in enumerate(chunks[:batches]):
        if f"ingest-{number}" not in done:
            step(f"ingest-{number}", (PROMPTS / f"{prompts}_ingest.txt").read_text(encoding="utf-8").format(
                files=" ".join(chunk), branches=listing))
    if batches is not None:
        return

    compile_prompt = (PROMPTS / f"{prompts}_compile.txt").read_text(encoding="utf-8")
    for slug in branches:
        if f"compile-{slug}" not in done and f" {slug}/" in "\n" .join(" " + l.split(" ", 1)[1] for l in _debt(work, plugin).splitlines()):
            step(f"compile-{slug}", compile_prompt.format(scope=slug))
    for attempt in range(3):
        if not _debt(work, plugin):
            break
        if f"pending-{attempt}" not in done:
            step(f"pending-{attempt}", compile_prompt.format(scope="pending"))
    _bash('bash "$PLUGIN/scripts/gen-index.sh"; bash "$PLUGIN/scripts/lint.sh" || true', work, plugin)
    print("debt left:", _debt(work, plugin) or "none")
