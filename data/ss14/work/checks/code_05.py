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
    text = code(changed)
    if not (re.search(r"class\s+\w+\s*:\s*(?:\w+\.)*Component\b", text) and re.search(r"void\s+Update\s*\(|AtmosDeviceUpdateEvent", text)):
        return {"done": False}
    accumulates = re.search(r"[-+]=\s*(?:TimeSpan\.FromSeconds\s*\(\s*)?(?:frameTime|args\.dt|dt|deltaTime)\b", text) \
        or re.search(r"\b(\w[\w.]*)\s*=\s*\1\s*[-+]\s*(?:frameTime|args\.dt|dt|deltaTime)\b", text)
    uses_time = re.search(r"\bCurTime\b", text)
    result = {"done": True, "compares_curtime": bool(uses_time) and not accumulates}
    if result["compares_curtime"]:
        generated = "AutoPausedField" in text and "AutoGenerateComponentPause" in text
        result["pause_aware"] = generated or "EntityUnpausedEvent" in text
        result["time_offset_serializer"] = "TimeOffsetSerializer" in text
    return result
