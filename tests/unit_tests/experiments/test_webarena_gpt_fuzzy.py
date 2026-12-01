import pytest

from scripts.experiments.webarena_parallel_chains.gpt_fuzzy import evaluator_answer, validate_judgments


@pytest.mark.parametrize(("messages", "expected"), [
    ([{"role": "assistant", "message": ' "Neither reviewer." '}], "neither reviewer."),
    ([{"role": "assistant", "message": "welcome"}, {"role": "user", "message": "task"}], "whatever"),
    ([{"role": "infeasible", "message": "cannot"}], "n/a"),
])
def test_actual_final_browsergym_answer(messages, expected):
    trajectory = [{"observation": {"chat_messages": messages}}, {"action": "noop()"}]
    assert evaluator_answer(trajectory) == expected


def test_judge_requires_exact_coverage_before_scoring():
    item = {"id": "a", "verdict": "different", "reason": "Missing the required reason."}
    assert validate_judgments({"judgments": [item]}, {"a"}) == {"a": item}
    with pytest.raises(ValueError):
        validate_judgments({"judgments": [item, item]}, {"a"})
    with pytest.raises(ValueError):
        validate_judgments({"judgments": [item]}, {"a", "b"})
