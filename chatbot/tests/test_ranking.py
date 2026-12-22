from hypothesis import given
from hypothesis import strategies as st

from chatbot.core.keywords import Bm25, word_pieces, words
from chatbot.core.ranking import best_first, fuse

RANKINGS = st.lists(st.lists(st.integers(0, 30), unique=True), max_size=4)


def test_a_rare_word_beats_a_common_one() -> None:
    texts = ["the tent is light", "the boots are heavy", "the tent has two doors"]
    scores = Bm25(texts, words).scores("the boots")
    assert best_first(scores)[0] == 1


def test_words_find_nothing_when_no_word_matches() -> None:
    assert best_first(Bm25(["a tent"], words).scores("kayak")) == []


def test_georgian_endings_only_match_in_pieces() -> None:
    texts = ["ქურთუკის რეცხვა", "კარვის გაშრობა"]
    question = "ქურთუკზე ლაქაა"
    assert best_first(Bm25(texts, words).scores(question)) == []
    assert best_first(Bm25(texts, word_pieces).scores(question)) == [0]


def test_decimal_comma_and_point_are_one_number() -> None:
    assert words("26,5 სმ") == words("26.5 სმ")


def test_agreement_beats_one_first_place() -> None:
    assert fuse([[1, 2], [3, 2]])[0] == 2


@given(RANKINGS)
def test_fusion_keeps_every_item_once(rankings: list[list[int]]) -> None:
    fused = fuse(rankings)
    assert len(fused) == len(set(fused))
    assert set(fused) == {item for ranking in rankings for item in ranking}


@given(st.lists(st.integers(0, 30), unique=True))
def test_fusing_a_ranking_with_itself_changes_nothing(ranking: list[int]) -> None:
    assert fuse([ranking, ranking]) == ranking
