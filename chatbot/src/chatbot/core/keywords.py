"""Keyword search: BM25 (Robertson and others, 1994) over whatever a tokenizer returns."""

import math
import re
from collections import Counter
from collections.abc import Callable, Sequence

type Tokenizer = Callable[[str], list[str]]

_WORD = re.compile(r"\w+(?:[.,]\d+)*")
_K1 = 1.2  # how fast repeating a word stops helping
_B = 0.75  # how much a long passage is held back


def words(text: str) -> list[str]:
    return _WORD.findall(text.lower().replace(",", "."))


def word_pieces(text: str, size: int = 4) -> list[str]:
    """Words cut into overlapping pieces, so ქურთუკი still meets ქურთუკის and ქურთუკზე."""
    pieces: list[str] = []
    for word in words(text):
        if len(word) <= size or word[0].isdigit():
            pieces.append(word)
        else:
            pieces.extend(word[i : i + size] for i in range(len(word) - size + 1))
    return pieces


class Bm25:
    def __init__(self, texts: Sequence[str], tokenizer: Tokenizer) -> None:
        self._tokenizer = tokenizer
        self._counts = [Counter(tokenizer(text)) for text in texts]
        lengths = [counts.total() for counts in self._counts]
        average = sum(lengths) / len(lengths) if any(lengths) else 1.0
        self._penalty = [_K1 * (1 - _B + _B * length / average) for length in lengths]
        found_in = Counter(token for counts in self._counts for token in counts)
        total = len(texts)
        self._weight = {
            token: math.log(1 + (total - n + 0.5) / (n + 0.5)) for token, n in found_in.items()
        }

    def scores(self, question: str) -> list[float]:
        tokens = [token for token in self._tokenizer(question) if token in self._weight]
        return [
            sum(
                self._weight[token] * counts[token] * (_K1 + 1) / (counts[token] + penalty)
                for token in tokens
            )
            for counts, penalty in zip(self._counts, self._penalty, strict=True)
        ]
