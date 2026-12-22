import json

import httpx
import pytest

from chatbot.core.hits import Hit
from chatbot.core.latin import LatinGeorgian
from chatbot.core.passages import Lang, Passage
from chatbot.services.assistant import Assistant, NotFoundHereError
from chatbot.services.chat_models import ChatModel, ModelError

LATIN = LatinGeorgian(["რა ღირს მიწოდება ქალაქში"], ["How much is delivery in the city"])
PRICE = Passage("ship#price", "ka", "მიწოდება", "ფასი", "8 ლარი", ("ship#price",))
TIME = Passage("ship#time", "ka", "მიწოდება", "დრო", "2 დღე", ("ship#time",))


class Fake:
    def __init__(self, reply: str, score: float = 0.9) -> None:
        self.reply = reply
        self.score = score
        self.asked: list[str] = []
        self.read: list[str] = []
        self.searched: list[tuple[str, Lang]] = []
        self.other_words: tuple[str, float] | None = None
        self.second = 0.0

    def assistant(self, *, again_below: float = 0) -> Assistant:
        def respond(request: httpx.Request) -> httpx.Response:
            system, question = json.loads(request.content)["messages"]
            self.asked.append(question["content"])
            self.read.append(system["content"])
            message = {"message": {"content": self.reply}}
            return httpx.Response(200, json={"choices": [message]})

        def search(question: str, lang: Lang) -> list[Hit]:
            self.searched.append((question, lang))
            if self.other_words and question == self.other_words[0]:
                return [Hit(PRICE, self.other_words[1])]
            hits = [Hit(PRICE, self.score)]
            return [*hits, Hit(TIME, self.second)] if self.second else hits

        model = ChatModel("fake", "http://x", 1, transport=httpx.MockTransport(respond))
        return Assistant(search, [model], LATIN, again_below=again_below)


def test_an_answer_carries_its_source_and_model() -> None:
    fake = Fake("8 ლარი [1].")
    answer = fake.assistant().ask("რა ღირს მიწოდება?")
    assert answer.checked.kind == "answer"
    assert answer.checked.sources == (PRICE,)
    assert answer.lang == "ka"
    assert answer.reply is not None
    assert answer.reply.model == "fake"


def test_nothing_relevant_means_no_model_is_called() -> None:
    fake = Fake("8 ლარი [1].", score=0.001)
    answer = fake.assistant().ask("What is the capital of Australia?")
    assert answer.checked.kind == "unknown"
    assert answer.checked.text.startswith("I don't know")
    assert fake.asked == []


def test_an_answer_without_a_source_becomes_i_dont_know() -> None:
    assert Fake("Probably 8 GEL.").assistant().ask("How much?").checked.kind == "unknown"


def test_georgian_in_latin_letters_is_searched_in_georgian_and_asked_as_typed() -> None:
    fake = Fake("8 ლარი [1].")
    answer = fake.assistant().ask("ra girs mitsodeba?")
    assert fake.searched == [("რა ღირს მიწოდება?", "ka")]
    assert fake.asked == ["ra girs mitsodeba?"]
    assert answer.lang == "ka"
    assert (answer.found.searched, answer.found.how) == ("რა ღირს მიწოდება?", "georgian")


def test_georgian_in_capital_letters_is_georgian() -> None:
    fake = Fake("8 ლარი [1].")
    assert fake.assistant().ask("ᲠᲐ ᲦᲘᲠᲡ Trail Club?").lang == "ka"
    assert fake.searched == [("რა ღირს Trail Club?", "ka")]


def test_a_question_searched_as_it_was_typed_says_so() -> None:
    for question in ("რა ღირს?", "ᲠᲐ ᲦᲘᲠᲡ?", "How much is delivery?"):
        assert Fake("8 [1].").assistant().ask(question).found.how == "typed"


def test_a_passage_left_out_is_not_read_and_the_others_still_are() -> None:
    fake = Fake("2 დღე [1].")
    fake.second = 0.5
    answer = fake.assistant().ask("რა ღირს მიწოდება?", without="ship#price")
    assert "8 ლარი" not in fake.read[0]
    assert "2 დღე" in fake.read[0]
    assert answer.checked.sources == (TIME,)
    assert [hit.passage for hit in answer.hits] == [TIME]


@pytest.mark.parametrize("second", [0, 0.001])
def test_without_the_only_passage_that_fits_no_model_is_asked(second: float) -> None:
    fake = Fake("8 ლარი [1].")
    fake.second = second
    answer = fake.assistant().ask("რა ღირს მიწოდება?", without="ship#price")
    assert (answer.checked.kind, answer.calls, fake.asked) == ("unknown", [], [])


def test_only_a_found_passage_can_be_left_out() -> None:
    fake = Fake("8 ლარი [1].")
    with pytest.raises(NotFoundHereError):
        fake.assistant().ask("რა ღირს მიწოდება?", without="returns#window")
    assert fake.asked == []


@pytest.mark.parametrize(("again", "best", "how"), [(0.6, 0.6, "reworded"), (0.1, 0.3, "typed")])
def test_a_weak_search_is_tried_in_other_words_and_the_better_one_wins(
    again: float, best: float, how: str
) -> None:
    fake = Fake("8 ლარი [1].", score=0.3)
    fake.other_words = ("8 ლარი [1].", again)
    answer = fake.assistant(again_below=0.5).ask("რა ღირს მიწოდება?")
    assert answer.hits[0].score == best
    assert answer.found.how == how
    assert len(answer.calls) == 2


def test_a_second_search_that_cant_be_made_changes_nothing() -> None:
    fake = Fake("", score=0.001)
    assert fake.assistant(again_below=0.5).ask("რა ღირს?").checked.kind == "unknown"
    with pytest.raises(ModelError):
        Fake("", score=0.3).assistant(again_below=0.5).ask("რა ღირს?")


@pytest.mark.parametrize("score", [0.5, 0.9])
def test_a_good_search_is_not_repeated(score: float) -> None:
    fake = Fake("8 ლარი [1].", score=score)
    fake.assistant(again_below=0.5).ask("რა ღირს მიწოდება?")
    assert len(fake.searched) == 1
