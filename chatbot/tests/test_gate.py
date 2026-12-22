from chatbot.evals.gate import worse


def test_one_lost_question_stops_the_merge() -> None:
    baseline = {"ka": {"hit_at_5": 23 / 24}}
    assert worse(baseline, {"ka": {"hit_at_5": 22 / 24}}) == ["ka hit_at_5: 0.917, was 0.958"]


def test_a_better_search_and_a_tiny_drop_pass() -> None:
    assert worse({"en": {"mrr": 0.9}}, {"en": {"mrr": 0.95}}) == []
    assert worse({"en": {"mrr": 0.9}}, {"en": {"mrr": 0.89}}) == []
