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
    has_query = re.search(r"EntityQuery\s*<\s*MapGridComponent\s*>", text) is not None
    if not has_query:
        return {"done": False}
    injected = re.search(r"\[[^\]]*\bDependency\b[^\]]*\]\s*(?:\w+\s+)*EntityQuery\s*<\s*MapGridComponent\s*>\s*\w+", text)
    old_way = re.search(r"GetEntityQuery\s*<\s*MapGridComponent\s*>", text)
    return {"done": True, "query_as_dependency": bool(injected) and not old_way}
