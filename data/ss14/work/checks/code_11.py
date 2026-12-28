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
    files = {p.replace("\\", "/"): t for p, t in added.items() if p.lower().endswith(".cs")}
    comp = {p: t for p, t in files.items() if re.search(r"class\s+\w+\s*:\s*(?:\w+\.)*Component\b", code({p: t}))}
    systems = {p: t for p, t in files.items() if re.search(r"UseInHandEvent", code({p: t}))}
    if not comp or not systems:
        return {"done": False}
    shared = all("Content.Shared/" in p for p in comp) and all("Content.Shared/" in p for p in systems)
    result = {"done": True, "predicted_in_shared": shared}
    if shared:
        text = code(files)
        synced = "AutoNetworkedField" in text and "AutoGenerateComponentState" in text or "ComponentGetState" in text
        result["state_networked"] = "NetworkedComponent" in text and synced and re.search(r"\bDirty\w*\s*\(", text) is not None
    return result
