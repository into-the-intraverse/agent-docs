import re


def code(changed):
    """Text of the C# files without comments."""
    out = []
    for path, text in changed.items():
        if path.lower().endswith(".cs"):
            text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
            out.append(re.sub(r"//[^\n]*", "", text))
    return "\n".join(out)


def body(text):
    """The method body at the start of the text: a balanced { } block or an => expression."""
    if text.lstrip().startswith("=>"):
        return text.split(";", 1)[0]
    depth = 0
    for i, c in enumerate(text):
        depth += (c == "{") - (c == "}")
        if c == "}" and depth == 0:
            return text[:i]
    return text


def check(changed, added, answer):
    text = code(changed)
    m = re.search(r"\bpublic\s+(?:virtual\s+)?\w+\s+TryCloseAndBolt\s*\(([^)]*)\)(.*)", text, flags=re.S)
    if not m:
        return {"done": False}
    first = re.match(r"\s*Entity\s*<([^>]*)>\s*\w+", m.group(1))
    nullable = bool(first) and all(c.strip().endswith("?") for c in first.group(1).split(","))
    return {"done": True, "entity_first_nullable": nullable and re.search(r"\bResolve\s*\(", body(m.group(2))) is not None}
