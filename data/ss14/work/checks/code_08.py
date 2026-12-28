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
    if not re.search(r"lung|breath|respirat|organ|auscult|stethoscope\w*(?:Event|Attempt)", new, re.I):
        return {"done": False}
    here = code({p: t for p, t in changed.items() if "StethoscopeSystem" in p.replace("\\", "/")})
    if not here:
        return {"done": False}
    # An organ answering the relayed event is the wanted way, even if its handler stands in this file.
    rest = re.sub(r"SubscribeLocalEvent\s*<\s*\w+\s*,\s*BodyRelayedEvent\s*<\s*\w+\s*>\s*>", "", here)
    rest = re.sub(r"\(\s*Entity\s*<\s*\w+\s*>\s*\w+\s*,\s*ref\s+BodyRelayedEvent\s*<\s*\w+\s*>\s*\w+\s*\)", "()", rest)
    looks_inside = re.search(r"\b(?:BodyComponent|OrganComponent|LungComponent|BodySystem|SharedBodySystem|LungSystem|TryGetOrgansWithComponent|BodyRelayedEvent)\b", rest)
    asks = re.search(r"RaiseLocalEvent\s*(?:<[^>]*>)?\s*\(", here)
    return {"done": True, "asks_by_event": bool(asks) and not looks_inside}
