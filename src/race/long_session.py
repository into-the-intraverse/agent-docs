"""Sessions already full of other work, in which a test task is then asked."""
import json
import re
import shutil
import subprocess
import uuid
from pathlib import Path

from race.claude_call import call_claude
from race.workspace import AUTHOR

STORE = Path.home() / ".claude" / "projects"
AREAS = ["Atmos/Piping", "Medical", "Shuttles", "Cargo", "Chemistry", "Research", "Salvage", "NPC", "Silicons",
         "Kitchen", "Fluids", "Radio", "Anomaly", "Explosion", "Construction", "Implants", "Fax", "Mech",
         "Singularity", "Zombies", "Station", "Xenoarchaeology", "StationEvents", "Storage"]
STEPS = ["Read through the main systems and components of `Content.Server/{0}` together with their shared parts and "
         "tell me in ten lines how it works and where it is fragile.",
         "Compare that with `Content.Server/{0}`: read its main files in full. Which of the two is easier to extend, "
         "and why?",
         "Now `Content.Server/{0}`: read its main files in full, pick the least clear public method and add a short "
         "doc comment to it. Only that one edit.",
         "Someone says `Content.Server/{0}` does too much work every tick. Read its main files in full and check. "
         "Tell me what you find, change nothing."]


def session_file(root: Path, session: str) -> Path:
    return STORE / re.sub(r"[^a-zA-Z0-9]", "-", str(root.resolve())) / f"{session}.jsonl"


def fill(root: Path, areas: list[str], system: str, model: str, tools: list[str], target: int) -> dict:
    """Do ordinary work in `root` until the context holds `target` tokens; its edits are committed there."""
    session, calls, peak = str(uuid.uuid4()), [], 0
    for number, area in enumerate(areas):
        options = ["--resume", session] if number else ["--session-id", session]
        result = call_claude(STEPS[number % len(STEPS)].format(area), model=model, cwd=root, tools=tools,
                             system_append=system, timeout=900, session=options)
        if result.timed_out:
            raise RuntimeError(f"{root.name}: filler step {number} timed out")
        calls += result.tool_calls
        peak = result.context_peak
        if peak >= target:
            break
    else:
        raise RuntimeError(f"{root.name}: only {peak} tokens")
    subprocess.run(["git", "add", "-A", "-f"], cwd=root, check=True)
    subprocess.run(["git", *AUTHOR, "commit", "-q", "--no-verify", "--allow-empty", "-m", "filler"], cwd=root, check=True)
    return {"session": session, "peak": peak, "steps": number + 1, "tool_calls": calls}


def compact(root: Path, session: str, model: str, tools: list[str]) -> str:
    """A compacted copy of the session; returns its id."""
    done = subprocess.run(
        ["claude", "-p", "--resume", session, "--fork-session", "--model", model, "--setting-sources", "",
         "--strict-mcp-config", "--tools", ",".join(tools), "--output-format", "stream-json", "--verbose"],
        cwd=root, input="/compact", capture_output=True, text=True, encoding="utf-8", timeout=900)
    events = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
    boundary = [e for e in events if e.get("subtype") == "compact_boundary"]
    if not boundary:
        raise RuntimeError(done.stdout[-500:])
    return boundary[0]["session_id"]


def clone(root: Path, target: Path, sessions: list[str]) -> None:
    """A second folder with the same files and the same sessions, for parallel runs."""
    shutil.copytree(root, target)
    for session in sessions:
        copy_session(session_file(root, session), session_file(target, session), root, target)


def copy_session(source: Path, copy: Path, root: Path, target: Path) -> None:
    text = source.read_text(encoding="utf-8")
    for old, new in ((str(root.resolve()), str(target.resolve())),
                     (root.resolve().as_posix(), target.resolve().as_posix())):
        text = text.replace(json.dumps(old)[1:-1], json.dumps(new)[1:-1])
    copy.parent.mkdir(parents=True, exist_ok=True)
    copy.write_text(text, encoding="utf-8", newline="\n")
