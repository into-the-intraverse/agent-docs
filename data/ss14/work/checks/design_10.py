import re

BAG = re.compile(r"(?<![\w])OreBag(?![\w])")
SPAWN_PATH = re.compile(r"/(roles|loadouts|backpacks)/", re.I)
SPAWN_TYPE = re.compile(r"(?m)^-\s+type:\s*(startingGear|loadout)\b")


def _strip(text):
    return re.sub(r"(?m)(^|\s)#.*$", "", text)


def _blocks(text):
    """Top-level prototypes of a YAML file."""
    return re.split(r"(?m)^(?=-\s)", _strip(text))


def check(changed, added, answer):
    added = {p.replace("\\", "/"): _strip(t) for p, t in added.items()}
    full = {p.replace("\\", "/"): t for p, t in changed.items()}
    hits = [p for p, t in added.items() if BAG.search(t)]
    done = bool(hits)
    result = {"done": done}
    if not done:
        return result

    def is_locker(path, name):
        """`name` stands in a locker fill of the salvage specialist in this file."""
        blocks = [b for b in _blocks(full.get(path, "")) if re.search(r"(?<!\w)%s(?!\w)" % re.escape(name), b)]
        if "/lockers/" in path.lower():
            return not blocks or any("salvage" in b.lower() for b in blocks)
        return any(re.search(r"(?m)^\s*(-\s+)?id:\s*\w*Locker\w*Salvage", b) for b in blocks)

    def is_spawn(path):
        return bool(SPAWN_PATH.search(path) or SPAWN_TYPE.search(full.get(path, "")))

    locker = any(is_locker(p, "OreBag") for p in hits)
    on_spawn = any(is_spawn(p) for p in hits)
    # The bag sits in a new container or table (a filled belt, a kit): see where that one is used.
    for p in hits:
        for block in _blocks(added[p]):
            own = re.search(r"(?m)^(?:-\s+|  )id:\s*[\"']?(\w+)", block)
            if not own or not BAG.search(block):
                continue
            name = own.group(1)
            for q, t in added.items():
                uses = [b for b in _blocks(t) if b != block and re.search(r"(?<!\w)%s(?!\w)" % name, b)]
                if uses:
                    locker = locker or is_locker(q, name)
                    on_spawn = on_spawn or is_spawn(q)
    result["job_gear_in_locker"] = locker and not on_spawn
    return result
