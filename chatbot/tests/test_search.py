import pytest

from chatbot.core.keywords import Bm25, word_pieces
from chatbot.core.passages import Lang, for_language
from chatbot.core.ranking import best_first
from chatbot.services.settings import Settings
from chatbot.services.shop import load_shop


@pytest.mark.parametrize(
    ("lang", "question"),
    [
        ("en", "Do you ship to Batumi?"),
        ("en", "Do you ship to Kutaisi?"),
        ("ka", "ბათუმში აგზავნით?"),
        ("ka", "ქუთაისში აგზავნით?"),
    ],
)
def test_the_delivery_price_is_found_by_the_name_of_a_town_with_a_shop(
    lang: Lang, question: str
) -> None:
    """The page said "other towns", so the live chat told of collecting there and not of sending."""
    pages = for_language(load_shop(Settings().store_dir), lang)
    scores = Bm25([page.searchable for page in pages], word_pieces).scores(question)
    assert "shipping#prices" in [pages[i].id for i in best_first(scores)[:3]]
