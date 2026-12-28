import re


def blocks(changed):
    """Prototype blocks of the YAML files without comments: (path, text)."""
    out = []
    for path, text in changed.items():
        if path.lower().endswith((".yml", ".yaml")):
            text = re.sub(r"(?m)(^|\s)#[^\n]*", r"\1", text.replace("\r", ""))
            out += [(path.replace("\\", "/"), b) for b in re.split(r"(?m)^(?=- type:)", text) if b.startswith("- type:")]
    return out


def field(block, name):
    m = re.search(rf"(?m)^(?:- |  ){name}:[ \t]*(.*)$", block)
    return m.group(1).strip().strip("'\"") if m else None


def component(block, name):
    """Text of one component of an entity prototype, None if absent."""
    m = re.search(rf"(?m)^([ \t]*)- type: {name}[ \t]*\n((?:\1[ \t]+.*\n?|[ \t]*\n)*)", block)
    return m.group(2) if m else None


def check(changed, added, answer):
    pins = [b for p, b in blocks(changed) if field(b, "type") == "entity" and "Pin" in (field(b, "id") or "")]
    bases = [b for b in pins if (field(b, "abstract") or "").lower() == "true"]
    if not bases or len(pins) - len(bases) < 3:
        return {"done": False}
    texture = r"(?m)(?:^|[\s{,])(?:sprite|state|texture|equippedState)\s*:\s*\S"
    return {"done": True, "no_texture_in_abstract_parent": not any(re.search(texture, b) for b in bases)}
