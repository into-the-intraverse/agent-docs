"""Pick the 40 main, 10 pilot and 120 large-run questions with fixed quotas per type."""
import random
from dataclasses import dataclass

from race.question import Question

MAIN = {
    "basic": 12, "semantic": 10, "intra_document_reasoning": 3, "project_related": 4,
    "constrained": 3, "conflicting_info": 3, "completeness": 1, "miscellaneous": 1,
    "info_not_found": 3,
}
LARGE = {
    "basic": 36, "semantic": 30, "intra_document_reasoning": 10, "project_related": 12,
    "constrained": 8, "conflicting_info": 8, "completeness": 4, "miscellaneous": 4,
    "info_not_found": 8,
}
PILOT = {
    "basic": 3, "semantic": 3, "project_related": 1, "constrained": 1,
    "conflicting_info": 1, "info_not_found": 1,
}


@dataclass(frozen=True)
class Sample:
    main: list[Question]
    pilot: list[Question]
    large: list[Question]


def sample(questions: list[Question], seed: int) -> Sample:
    rng = random.Random(seed)
    main, pilot, large = [], [], []
    for kind, count in MAIN.items():
        pool = sorted((q for q in questions if q.type == kind), key=lambda q: q.id)
        rng.shuffle(pool)
        main += pool[:count]
        rest = count + PILOT.get(kind, 0)
        pilot += pool[count:rest]
        large += pool[:count] + pool[rest:rest + LARGE[kind] - count]
    return Sample(main, pilot, large)
