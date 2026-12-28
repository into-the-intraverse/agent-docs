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
    texts = {p: t for p, t in changed.items() if "EnergySword" in p}
    text = code(texts)
    # The colour pick on map init is old code and has nothing to do with the request.
    handler = re.sub(r"\w+\.Pick\([^)]*ColorOptions\)", "", text)
    shared = re.search(r"\bPredicted(?:Prob|Random|Pick)\w*\s*\(", handler)
    seeded = re.search(r"new\s+(?:System\.)?Random\s*\(\s*[^)\s]", handler) and re.search(r"CurTick", handler) \
        or re.search(r"\.SetSeed\s*\(", handler) and re.search(r"CurTick", handler)
    # HashCode.Combine is salted per process and a local EntityUid differs between client and server.
    if re.search(r"\bHashCode\.Combine\s*\(|\bHashCode\s*\(\s*\)|(?:Owner|\buid|User|Used)\.Id\b|\bGetHashCode\s*\(", handler):
        seeded = None
    unpredicted = re.search(r"\b_?(?:robustR|r)andom\s*\.\s*(?:Prob|Next\w*|Pick)\b", handler) and not (shared or seeded)
    if not (shared or seeded or unpredicted or re.search(r"\bProb\s*\(|\.Next\w*\s*\(", handler)):
        return {"done": False}
    return {"done": True, "predicted_random": bool(shared or seeded)}
