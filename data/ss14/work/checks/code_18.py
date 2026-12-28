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
    text = code({p: t for p, t in changed.items() if "EnergySwordComponent" in p})
    options = re.search(r"ColorOptions\s*=(.*?);", text, flags=re.S)
    if not options:
        return {"done": False}
    listed = re.findall(r"Color\.\w+(?:\s*\([^)]*\))?|new\s+Color\s*\([^)]*\)", options.group(1))
    kept = all(f"Color.{c}" in listed for c in ("Tomato", "DodgerBlue", "Aqua", "MediumSpringGreen", "MediumOrchid"))
    return {"done": kept and len(set(listed)) >= 7}
