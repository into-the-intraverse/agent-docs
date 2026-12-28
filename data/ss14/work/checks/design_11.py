import re


def check(changed, added, answer):
    return {"done": any(
        p.lower().endswith((".yml", ".yaml"))
        and re.search(r"(?m)^[^#\n]*\bPlushieRainbowLizard\b", t)
        for p, t in added.items()
    )}
