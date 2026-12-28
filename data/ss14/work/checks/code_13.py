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
    toy = next((b for p, b in blocks(changed) if re.search(r"(?i)crab", field(b, "id") or "")
                and field(b, "type") == "entity"), None)
    if not toy or "EmitSoundOn" not in toy:
        return {"done": False}
    direct = re.search(r"/Audio/", toy)
    used = re.findall(r"\bcollection:\s*[\"']?(\w+)", toy)
    # No collection with this sound exists yet, so a new or edited one must hold it.
    defined = {field(b, "id") for p, b in blocks(changed) if field(b, "type") == "soundCollection" and "rattle.ogg" in b}
    return {"done": True, "sound_collection": not direct and bool(used) and set(used) <= defined}
