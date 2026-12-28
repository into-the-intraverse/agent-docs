import pytest

from race.claude_call import CallResult
from race.judge import JudgeFailed, judge, strip_citations
from race.question import Question

Q = Question("q", "basic", "How many?", ["dsid_1"], "Ten {braces}", ["It is ten.", "Since May."])


def replies(*texts):
    prompts, queue = [], list(texts)

    def call(prompt):
        prompts.append(prompt)
        return CallResult(queue.pop(0), 1.0)
    return call, prompts


def test_judge_reads_both_verdicts():
    call, prompts = replies('```json\n{"reason": "ok", "aligned": "yes"}\n```', '["yes", "no"]')
    score = judge(Q, "Ten", call)
    assert (score.correct, score.facts, score.completeness, score.overall) == (True, [True, False], 0.5, 0.5)
    assert "Ten {braces}" in prompts[0] and "2. Since May." in prompts[1]


def test_overall_is_correct_times_completeness():
    call, _ = replies('{"reason": "x", "aligned": "no"}', '["yes", "yes"]')
    assert judge(Q, "a", call).overall == 0


def test_bad_judge_json_retries_twice_then_raises():
    call, prompts = replies("hmm", "hmm", "hmm")
    with pytest.raises(JudgeFailed):
        judge(Q, "a", call)
    assert len(prompts) == 3


def test_wrong_number_of_facts_is_retried():
    call, prompts = replies('{"reason": "x", "aligned": "yes"}', '["yes"]', '["yes", "yes"]')
    assert judge(Q, "a", call).facts == [True, True] and len(prompts) == 3


def test_empty_answer_scores_wrong_without_judge_call():
    call, prompts = replies()
    score = judge(Q, "", call)
    assert not score.correct and score.facts == [False, False] and prompts == []


@pytest.mark.parametrize("raw,clean", [
    ("Ten [[billing/limits]].", "Ten."),
    ("Ten (wiki/billing/limits.md).", "Ten."),
    ("Ten (`atoms/a/b-c.md`) since May.", "Ten since May."),
    ("Ten (Document 3, ID: dsid_0123456789abcdef0123456789abcdef).", "Ten."),
    ("Ten.\n\n**Sources:**\n- wiki/a/b.md\n- c", "Ten."),
    ("Ten.\n\nSource: billing/limits", "Ten."),
    ("Limits: ten (since May).\nSources of load: two.", "Limits: ten (since May).\nSources of load: two."),
])
def test_strip_citations(raw, clean):
    assert strip_citations(raw) == clean
