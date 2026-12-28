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


OWN_TAGS = ("FoodNoodles", "FoodNoodlesMeatball", "FoodNoodlesSpesslaw", "FoodNoodlesChowmein")


def tags(block):
    text = component(block, "Tag") or ""
    return set(re.findall(r"[A-Za-z]\w*", text.split("tags:", 1)[1])) if "tags:" in text else None


def check(changed, added, answer):
    ents = {field(b, "id"): b for p, b in blocks(changed) if field(b, "type") == "entity"}
    base = ents.get("FoodNoodlesBase")
    lists = {i: tags(b) for i, b in ents.items() if i and i.startswith("FoodNoodles")}
    if base is None or not any("Pasta" in (t or ()) for t in lists.values()):
        return {"done": False}
    base_tags = lists["FoodNoodlesBase"] or set()

    def effective(i):
        return lists[i] if lists.get(i) is not None else base_tags

    return {
        "done": True,
        "children_repeat_new_tag": all("Pasta" in effective(i) for i in lists if i != "FoodNoodlesBase")
        and all(i in lists for i in OWN_TAGS),
    }
