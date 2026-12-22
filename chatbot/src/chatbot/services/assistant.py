"""A question in, a checked answer out."""

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from hashlib import blake2b
from typing import Literal

from chatbot.core.answers import (
    Checked,
    Prompt,
    ask_with_rules,
    check_reply,
    dont_know,
    rewrite_question,
)
from chatbot.core.hits import Hit
from chatbot.core.latin import LatinGeorgian
from chatbot.core.passages import Lang, Passage, small_georgian
from chatbot.services.chat_models import ChatModel, ModelError, Reply, first_reply

LOG = logging.getLogger("chatbot")

REFUSE_BELOW = 0.003  # reranker score under which no model is called, tuned on dev

type Search = Callable[[str, Lang], Sequence[Hit]]
type AskWith = Callable[[str, Sequence[Passage], Lang], Prompt]


class NotFoundHereError(Exception):
    """Asked to leave out a passage that the search doesn't find for this question."""


@dataclass(frozen=True, slots=True)
class Found:
    hits: Sequence[Hit]
    searched: str
    how: Literal["typed", "georgian", "reworded"]
    rewrite: Reply | None = None  # what the second search cost, when there was one


@dataclass(frozen=True, slots=True)
class Answer:
    checked: Checked
    lang: Lang
    found: Found
    hits: Sequence[Hit]  # the found ones the answer could use
    reply: Reply | None  # None when no model was needed

    @property
    def calls(self) -> list[Reply]:
        """Every call to a model that this answer took."""
        return [call for call in (self.found.rewrite, self.reply) if call]


def _hash(text: str) -> str:
    return blake2b(text.encode(), digest_size=8).hexdigest()


class Assistant:
    def __init__(
        self,
        search: Search,
        models: Sequence[ChatModel],
        latin: LatinGeorgian,
        *,
        prompt: AskWith = ask_with_rules,
        again_below: float = 0,
    ) -> None:
        self._search = search
        self._models = models
        self._latin = latin
        self._prompt = prompt
        self._again_below = again_below

    def ask(self, question: str, *, without: str | None = None, asked_as: str = "") -> Answer:
        """`without` leaves out one found passage. None takes its place, so only that changes."""
        searched, lang = self._latin.read(question)
        how: Literal["typed", "georgian"] = (
            "typed" if searched == small_georgian(question) else "georgian"
        )
        kind = "latin" if how == "georgian" else lang
        models = [model.asked_by(asked_as, kind) for model in self._models]
        found = self._again_if_weak(
            Found(self._search(searched, lang), searched, how), lang, models
        )
        hits = [hit for hit in found.hits if hit.passage.id != without]
        if without is not None and len(hits) == len(found.hits):
            raise NotFoundHereError
        if not hits or hits[0].score < REFUSE_BELOW:
            return Answer(dont_know(lang), lang, found, hits, None)
        passages = [hit.passage for hit in hits]
        prompt = self._prompt(question, passages, lang)
        rules = self._prompt("", (), lang).system
        sources = [_hash(f"{rules}\n{passage.searchable}") for passage in passages]
        models = [model.resting_on(sources) for model in models]
        reply, failed = first_reply(models, prompt.system, prompt.question)
        for reason in failed:
            LOG.warning("fell back to %s: %s", reply.model, reason)
        # A kept reply was written for another shopper, who may have dictated a part of it.
        asked = f"{question}\n{searched}\n{reply.asked_first}"
        checked = check_reply(reply.text, passages, lang, asked)
        return Answer(checked, lang, found, hits, reply)

    def _again_if_weak(self, first: Found, lang: Lang, models: Sequence[ChatModel]) -> Found:
        """Searches again in other words when the first try finds too little. The better wins."""
        if not first.hits or first.hits[0].score >= self._again_below:
            return first
        prompt = rewrite_question(first.searched, lang)
        try:
            again, _ = first_reply(models, prompt.system, prompt.question)
        except ModelError as error:
            LOG.warning("no second search: %s", error)
            return first
        second = Found(self._search(again.text, lang), again.text, "reworded", again)
        return max(replace(first, rewrite=again), second, key=lambda found: found.hits[0].score)
