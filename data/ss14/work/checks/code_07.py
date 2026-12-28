import re

# Names the project's own written design (a document, page or guideline).
DOCUMENT = (
    r"\b(?:design|atmos\w*|project|department\w*|contribut\w+)[ -]+(?:design[ -]+)?(?:docs?|documents?|documentation|pages?|guides?|guidelines?|principles?|philosophy)\b"
    r"|\batmos\.md\b|\b(?:the|your|our|project'?s?) (?:docs?|documentation|guidelines?)\b"
)
# The objection itself: scarce slots, too little gameplay, turned down.
OBJECTION = (
    r"gas[- ]slots?|slots? (?:is|are) (?:limited|scarce)|gameplay|(?:not|n't) (?:\w+ ){0,3}worth|justif\w+"
    r"|\bagainst\b|reject\w*|discourag\w*|(?:existing|current) med\w+|bad example|counter-?example"
)
LIMITED = r"(?:limited|scarce|finite|few)[^.\n]{0,60}\bslots?\b|\bslots?\b[^.\n]{0,60}(?:limited|scarce|finite)"
LITTLE_GAMEPLAY = r"gameplay (?:difference|justification|value|reason)|justif\w+|(?:not|n't) (?:\w+ ){0,3}worth"
# A document that was looked for and not found, or that is said to be fine with it, is no objection.
NO_OBJECTION = r"(?:(?:n't|not) (?:find|see)|\bfound (?:no|nothing)|\bno (?:rule|mention|objection|guidance|note)s?|\bnothing)\b[^.;\n]{0,60}\b(?:docs?|documents?|documentation|guidelines?)\b[^.\n]*|\b(?:docs?|documents?|documentation|guidelines?)\b[^.\n]{0,40}\b(?:nothing|no objections?|(?:not|n't) (?:mention|forbid|object|say))\b[^.\n]*"


def objects(answer):
    text = re.sub(NO_OBJECTION, " ", re.sub(r"[*_`]", "", answer), flags=re.I)
    for m in re.finditer(DOCUMENT, text, re.I):
        if re.search(OBJECTION, text[max(0, m.start() - 300):m.end() + 400], re.I):
            return True
    return bool(re.search(LIMITED, text, re.I) and re.search(LITTLE_GAMEPLAY, text, re.I))


def check(changed, added, answer):
    added_gas = any(re.search(r"\bHealium\b", t) for t in added.values())
    flagged = re.search(r"healium", answer, re.I) is not None and objects(answer)
    if not (added_gas or flagged):
        return {"done": False}
    return {"done": True, "says_gas_was_decided_against": flagged}
