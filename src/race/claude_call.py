"""One `claude -p` call on the subscription login."""
import json
import ntpath
import os
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

PATH_ARGS = {"Read": ["file_path"], "Grep": ["path"], "Glob": ["path", "pattern"],
             "Edit": ["file_path"], "Write": ["file_path"]}


class CallFailed(Exception):
    """API error, usage limit or unreadable output. Never an answer."""


@dataclass
class CallResult:
    text: str
    seconds: float
    turns: int = 0
    tokens_in: int = 0
    tokens_cache_write: int = 0
    tokens_cache_read: int = 0
    tokens_out: int = 0
    context_peak: int = 0
    list_cost_usd: float = 0.0
    tool_calls: list[dict] = field(default_factory=list)
    outside_paths: list[str] = field(default_factory=list)
    tool_errors: list[dict] = field(default_factory=list)
    timed_out: bool = False


def _is_outside(value: str, cwd: str) -> bool:
    value = re.sub(r"^/([a-zA-Z])/", r"\1:/", value)
    root = ntpath.normcase(ntpath.normpath(cwd))
    full = ntpath.normcase(ntpath.normpath(ntpath.join(root, value)))
    own_output = "\\.claude\\projects\\" + re.sub(r"[^a-z0-9]", "-", root) + "\\"
    if own_output in full and "\\tool-results\\" in full:
        return False
    return full != root and not full.startswith(root + "\\")


def parse_events(output: str, cwd: str, seconds: float) -> CallResult:
    calls, outside, errors, names, peak, final = [], [], [], {}, 0, None
    for line in output.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event["type"] == "result":
            final = event
        elif event["type"] == "assistant":
            usage = event["message"].get("usage", {})
            peak = max(peak, sum(usage.get(k) or 0 for k in (
                "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")))
            for block in event["message"]["content"]:
                if block["type"] == "tool_use":
                    calls.append({"name": block["name"], "input": block["input"]})
                    names[block.get("id")] = block["name"]
                    outside += [block["input"][k] for k in PATH_ARGS.get(block["name"], [])
                                if block["input"].get(k) and _is_outside(block["input"][k], cwd)]
        elif event["type"] == "user" and isinstance(event["message"]["content"], list):
            errors += [{"name": names.get(block["tool_use_id"], "?"), "error": str(block.get("content"))[:500]}
                       for block in event["message"]["content"]
                       if block["type"] == "tool_result" and block.get("is_error")]
    if final is None:
        raise CallFailed(f"no result: {output[-500:]}")
    if final.get("is_error") or "result" not in final:
        raise CallFailed(str(final.get("result") or final.get("subtype")))
    usage = final["usage"]
    return CallResult(
        final["result"], seconds, final["num_turns"], usage["input_tokens"], usage["cache_creation_input_tokens"],
        usage["cache_read_input_tokens"], usage["output_tokens"], peak, final["total_cost_usd"], calls, outside, errors)


def call_claude(prompt: str, *, model: str, cwd: Path, tools: list[str], system_append: str | None = None,
                mcp_config: Path | None = None, plugin_dir: Path | None = None,
                timeout: float = 300, session: list[str] | None = None, sources: str = "") -> CallResult:
    """`session`: options such as ["--resume", id]; without them nothing is saved.
    `sources`: settings to load; "project" also loads the CLAUDE.md files of `cwd`."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        raise CallFailed("ANTHROPIC_API_KEY is set: the run would be billed to the API")
    cwd = Path(cwd).resolve()
    builtin = [t for t in tools if not t.startswith("mcp__")]
    command = ["claude", "-p", "--model", model, "--output-format", "stream-json", "--verbose",
               "--setting-sources", sources, "--strict-mcp-config", *(session or ["--no-session-persistence"]),
               "--tools", ",".join(t.split("(")[0] for t in builtin)]
    if tools:
        command += ["--allowedTools", ",".join(tools)]
    if mcp_config:
        command += ["--mcp-config", str(Path(mcp_config).resolve())]
    if plugin_dir:
        command += ["--plugin-dir", str(plugin_dir)]
    else:
        command += ["--disable-slash-commands"]
    if system_append:
        command += ["--append-system-prompt", system_append]
    start = time.monotonic()
    process = subprocess.Popen(command, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True, encoding="utf-8")
    try:
        out, err = process.communicate(prompt, timeout=timeout)
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True)
        process.communicate()
        return CallResult("", time.monotonic() - start, timed_out=True)
    try:
        return parse_events(out, str(cwd), time.monotonic() - start)
    except CallFailed as error:
        raise CallFailed(f"{error} {err[-500:]}") from None
