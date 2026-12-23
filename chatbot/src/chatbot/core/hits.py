"""What a search finds: a passage, how well it fits, and where each search put it."""

from dataclasses import dataclass

from chatbot.core.passages import Passage


@dataclass(frozen=True, slots=True)
class Places:
    """Where each search put a passage, from 1. None when it wasn't among its best."""

    by_keywords: int | None = None
    by_meaning: int | None = None


@dataclass(frozen=True, slots=True)
class Hit:
    passage: Passage
    score: float  # how near its meaning is to the question's, from 0 to 1
    places: Places = Places()
