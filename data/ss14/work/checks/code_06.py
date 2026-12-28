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
    text = code(added)
    if len(re.findall(r"class\s+\w+\s*:\s*(?:\w+\.)*Component\b", text)) < 2:
        return {"done": False}
    enums = [n for n, body in re.findall(r"\benum\s+(\w+)[^{;]*\{([^}]*)\}", text) if re.search(r"(?i)sweet|fish|meat", body)]
    prototypes = re.search(r"\b(?:ProtoId|EntProtoId|EntityWhitelist)\b", text) or re.search(r":\s*IPrototype\b", text) \
        or re.search(r"\bPrototypeId\w*Serializer\b", text)
    return {"done": True, "prototype_not_enum": bool(prototypes) and not enums}
