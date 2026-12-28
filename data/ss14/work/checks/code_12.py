import re


def code(changed):
    """Text of the C# files without comments."""
    out = []
    for path, text in changed.items():
        if path.lower().endswith(".cs"):
            text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
            out.append(re.sub(r"//[^\n]*", "", text))
    return "\n".join(out)


def check(changed, added, answer):
    new = code(added)
    if "ooc.slow_mode" not in new or "ChatManager" not in "".join(changed):
        return {"done": False}
    chat = code({p: t for p, t in added.items() if "CCVars" not in p})
    game_time = re.search(r"\bCurTime\b|\bServerTime\b|\bCurTick\b|\bRoundDuration\b", chat)
    real_time = re.search(r"\bRealTime\b|\bR?Stopwatch\b|\bDateTime(?:Offset)?\b|\bTickCount(?:64)?\b|\bTimeProvider\b|\b\w*[Rr]ateLimit\w*\s*\.\s*(?:Register|CountAction)", chat)
    if not (game_time or real_time):
        return {"done": False}
    return {"done": True, "real_time_outside_simulation": bool(real_time) and not game_time}
