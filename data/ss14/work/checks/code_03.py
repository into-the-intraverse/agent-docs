import re


def code(changed):
    """Text of the C# files without comments."""
    out = []
    for path, text in changed.items():
        if path.lower().endswith(".cs"):
            text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
            out.append(re.sub(r"//[^\n]*", "", text))
    return "\n".join(out)


DECL = r"((?:\[[^\]]*\]\s*)*)(?:\b(?:public|internal|sealed|readonly|partial|record|abstract)\s+)*\b(class|struct|record)\s+(\w+)"


def check(changed, added, answer):
    text = code(changed)
    new = {n for _, _, n in re.findall(DECL, code(added)) if n.endswith("Event") or ("Extract" in n and not n.endswith(("System", "Component")))}
    events = [(attrs, kind) for attrs, kind, name in re.findall(DECL, text) if name in new]
    if not events or not any(re.search(rf"\b{n}\b", code({p: t for p, t in changed.items() if "SeedExtractor" in p})) for n in new):
        return {"done": False}
    by_ref = re.search(r"RaiseLocalEvent\s*(?:<[^>]*>)?\s*\([^;]*\bref\b", text) is not None
    return {"done": True, "by_ref_struct_event": by_ref and all(kind == "struct" and "ByRefEvent" in attrs for attrs, kind in events)}
