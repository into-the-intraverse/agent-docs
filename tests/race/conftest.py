import pytest

from race.question import Question

TYPES = {
    "basic": 40, "semantic": 35, "intra_document_reasoning": 12, "project_related": 15,
    "constrained": 10, "conflicting_info": 10, "completeness": 5, "miscellaneous": 5,
    "info_not_found": 10, "high_level": 5,
}


@pytest.fixture
def questions():
    out = []
    for kind, count in TYPES.items():
        for i in range(count):
            docs = [] if kind in ("info_not_found", "high_level") else [f"dsid_{kind}_{i}"]
            out.append(Question(f"q_{kind}_{i}", kind, f"{kind} topic{i} alpha", docs, "gold", ["fact"]))
    return out
