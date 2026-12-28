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


ORDER = ["type", "abstract", "parent", "id", "categories", "name", "suffix", "description", "components"]


def check(changed, added, answer):
    item = next((b for p, b in blocks(changed) if re.fullmatch(r"(?i)moollet", field(b, "id") or "") and field(b, "type") == "entity"), None)
    if not item:
        return {"done": False}
    keys = [k for k in re.findall(r"(?m)^(?:- |  )(\w+):", item) if k in ORDER]
    return {"done": True, "field_order": keys == sorted(keys, key=ORDER.index)}
