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
    if not re.search(r"class\s+\w+\s*(?:\(\s*\)\s*)?:\s*(?:\w+\.)*EntitySystem\b", new) or "PowerChangedEvent" not in new:
        return {"done": False}
    fields = re.findall(r"\[[^\]]*\bDependency\b[^\]]*\]([^;=]*)", new)
    if not fields:
        return {"done": False}
    # Every class that holds a dependency must be partial.
    partial = True
    for m in re.finditer(r"\[[^\]]*\bDependency\b", new):
        classes = re.findall(r"((?:\w+\s+)*)class\s+\w+", new[:m.start()])
        partial = partial and bool(classes) and "partial" in classes[-1]
    return {"done": True, "no_readonly_dependency": partial and not any(re.search(r"\breadonly\b", f) for f in fields)}
