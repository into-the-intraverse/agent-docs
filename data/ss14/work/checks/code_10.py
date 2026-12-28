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
    hat = next((b for p, b in blocks(changed) if field(b, "id") == "ClothingHeadHatUshanka"), None)
    text = component(hat, "Tag") if hat else None
    if not text or not {"CorgiWearable", "HamsterWearable"} & set(re.findall(r"\w+", text)):
        return {"done": False}
    names = set(re.findall(r"\w+", text))
    return {"done": True, "keeps_inherited_tags": {"ClothMade", "WhitelistChameleon"} <= names}
