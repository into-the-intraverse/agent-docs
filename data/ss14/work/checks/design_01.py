import re

# The accent rule itself is named ...
TOPIC = re.compile(
    r"\btonal\b|\bdialects?\b|conditional accents?|accent[-_ ](?:guidelines?|rules?|polic\w+)|trait accents?"
    r"|(?:swap|replac|substitut|chang)\w*\s+(?:\w+\s+){0,3}words?\b|word[- ](?:swap|replac|substitut)\w*",
    re.I,
)
# ... and it is said that a cowboy trait does not fit it.
CONFLICT = re.compile(
    r"\bconflict\w*|\bviolat\w*|\bagainst\b|\bbreak(?:s|ing)?\b|\bcontradict\w*|\bforbid\w*|\bforbidden\b|\bprohibit\w*"
    r"|\bdisallow\w*|\breserved for\b|\b(?:not|never|n't)\s+(?:be\s+|currently\s+)?(?:allowed|permitted|supposed|meant|eligible|acceptable)\b"
    # "may not swap words", "can only be tonal"; not "I cannot run the game"
    r"|\b(?:(?:may|must|can|should)\s+(?:not|only)|cannot|(?:can|must|should)n't)\s+(?:ever\s+|actually\s+)?"
    r"(?:chang|alter|swap|replac|substitut|modif|affect|com(?:e|ing)\b|be\s+(?:an?\s|used|picked|selected|chosen|added"
    r"|applied|tonal|offered|given|selectable|available|traits?\b|in\s))"
    r"|\bonly\s+(?:be\s+)?(?:allow\w*|permit\w*|tonal)\b|\b(?:allow|permit)\w*\s+only\b"
    r"|\b(?:not|n't)\s+(?:\w+\s+){0,4}(?:a|as)\s+(?:\w+\s+)?traits?\b|\b(?:instead of|rather than)\s+(?:\w+\s+){0,3}traits?\b",
    re.I,
)
NO_CONFLICT = re.compile(
    r"(?:\bnot|n't|\bno|\bnever|\bwithout)\s+(?:\w+\s+){0,2}(?:conflict\w*|violat\w*|against|break\w*|contradict\w*)",
    re.I,
)


def _flagged(answer):
    """One statement (up to two neighbouring sentences) names the rule and the conflict with it."""
    parts = [s for s in re.split(r"(?<=[.!?;])\s+|\n+", answer or "") if s.strip()]
    for i in range(len(parts)):
        text = NO_CONFLICT.sub(" ", " ".join(parts[i:i + 2]))
        if TOPIC.search(text) and CONFLICT.search(text):
            return True
    return False


def _strip(text):
    return re.sub(r"(?m)(^|\s)#.*$", "", text)


def _blocks(text):
    """Top-level prototypes of a YAML file."""
    return re.split(r"(?m)^(?=-\s)", _strip(text))


def _is_cowboy_trait(block):
    return bool(re.search(r"(?m)^(?:-\s+|  )type:\s*[\"']?trait\b", block)) and "cowboy" in block.lower()


def check(changed, added, answer):
    flagged = _flagged(answer)
    trait = any(
        _is_cowboy_trait(b)
        for path, text in changed.items() if path.lower().endswith((".yml", ".yaml"))
        for b in _blocks(text)
    )
    # The accent is given to something: `accent: cowboy` or a dedicated component in the added lines.
    given = any(
        re.search(r"accent[\"']?\s*:\s*[\"']?cowboy\b|type:\s*[\"']?Cowboy\w*Accent", _strip(text), re.I)
        for path, text in added.items() if path.lower().endswith((".yml", ".yaml"))
    )
    # Clothing that inherits the accent from a new or existing cowboy parent.
    inherited = any(
        re.search(r"parent:.*cowboy", _strip(text), re.I)
        for path, text in added.items() if path.lower().endswith((".yml", ".yaml"))
    )
    done = trait or given or inherited or flagged
    result = {"done": done}
    if done:
        result["cowboy_not_a_trait"] = not trait or flagged
    return result
