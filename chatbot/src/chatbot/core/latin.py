"""Georgian typed in Latin letters, as in "ra girs mitana": spotted, and put in Georgian letters.

Everyone types it a little differently, and one Latin letter can stand for two Georgian ones. So a
small model of which letters follow which, learned from the shop's own pages, picks the likeliest.
"""

import math
import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence

from chatbot.core.passages import Lang, language_of, small_georgian

# Every Georgian letter with the ways people type it. The first is the most common.
_TYPED: dict[str, tuple[str, ...]] = {
    "ა": ("a",),
    "ბ": ("b",),
    "გ": ("g",),
    "დ": ("d",),
    "ე": ("e",),
    "ვ": ("v",),
    "ზ": ("z",),
    "თ": ("t",),
    "ი": ("i",),
    "კ": ("k",),
    "ლ": ("l",),
    "მ": ("m",),
    "ნ": ("n",),
    "ო": ("o",),
    "პ": ("p",),
    "ჟ": ("zh", "j"),
    "რ": ("r",),
    "ს": ("s",),
    "ტ": ("t",),
    "უ": ("u",),
    "ფ": ("f", "p", "ph"),
    "ქ": ("q", "k"),
    "ღ": ("g", "gh"),
    "ყ": ("y", "k", "q"),
    "შ": ("sh",),
    "ჩ": ("ch",),
    "ც": ("c", "ts"),
    "ძ": ("dz",),
    "წ": ("w", "ts"),
    "ჭ": ("ch", "tch"),
    "ხ": ("x", "kh"),
    "ჯ": ("j",),
    "ჰ": ("h",),
}
_LONGEST = 3
_CONTEXT = 3
_BEAM = 40
_RARER_WAY = -1.0  # added to a spelling for each letter not typed the most common way
_LATIN_WORD = re.compile(r"[a-zA-Z]+")
_TERM = r"\b(?ai:wi-fi|gore-tex|usb-c|e-mail|t-shirt)\b"  # Georgians type these in Latin letters
_NOT_A_HINT = re.compile(_TERM)
# In "Club-is" and "Visa-ti" the part after the hyphen is a Georgian ending.
_TO_READ = re.compile(rf"(?P<term>{_TERM})|(?P<ending>(?<=\w-)[a-z]{{1,3}}\b)|[a-zA-Z]+")
# Measured on short questions (docs/decisions.md). One word says little: "pajamas" scores 9 for
# Georgian, and "fasi" 13. A word that the English pages use counts against it.
_SURE_FROM_ONE_WORD = 12
_KNOWN_IN_ENGLISH = 7
_GEORGIAN_WORD = re.compile(r"[ა-ჰ]+")


def _reversed(typed: Mapping[str, Sequence[str]]) -> dict[str, list[str]]:
    letters: dict[str, list[str]] = {}
    for georgian, ways in typed.items():
        for way in ways:
            letters.setdefault(way, []).append(georgian)
    return letters


MEANS = _reversed(_TYPED)


class Letters:
    """How likely each letter is after the few before it, in the words it has seen."""

    def __init__(self, words: Iterable[str]) -> None:
        self._after: Counter[tuple[str, str]] = Counter()
        self._seen: Counter[str] = Counter()
        for word in words:
            for i, letter in enumerate(word + "$"):
                for size in range(_CONTEXT + 1):
                    context = ("^" * _CONTEXT + word)[i + _CONTEXT - size : i + _CONTEXT]
                    self._after[context, letter] += 1
                    self._seen[context] += 1
        self._alphabet = len({letter for _, letter in self._after}) + 1

    def next(self, before: str, letter: str) -> float:
        """The log of the chance. Contexts it hasn't seen fall back to shorter ones."""
        chance = 1 / self._alphabet
        for size in range(_CONTEXT + 1):
            context = ("^" * _CONTEXT + before)[len(before) + _CONTEXT - size :]
            seen = self._seen[context]
            chance = (self._after[context, letter] + 2 * chance) / (seen + 2)
        return math.log(chance)

    def word(self, word: str) -> float:
        return sum(self.next(word[:i], letter) for i, letter in enumerate(word + "$"))


def _georgian_words(texts: Iterable[str]) -> list[str]:
    return [word for text in texts for word in _GEORGIAN_WORD.findall(text)]


def _latin_words(texts: Iterable[str]) -> list[str]:
    return [word.lower() for text in texts for word in _LATIN_WORD.findall(text)]


class LatinGeorgian:
    def __init__(self, georgian_texts: Sequence[str], english_texts: Sequence[str]) -> None:
        georgian = _georgian_words(georgian_texts)
        english = _latin_words(english_texts)
        self._georgian = Letters(georgian)
        self._english = Letters(english)
        styles = (0, -1)  # one letter each where possible, and with pairs such as "ts" and "kh"
        self._typed = Letters(
            "".join(_TYPED[letter][style] for letter in word)
            for word in georgian
            for style in styles
        )
        # Trail Club, Visa: written in Latin letters on the Georgian pages too.
        self._names = frozenset(_latin_words(georgian_texts))
        self._english_words = frozenset(english)

    def read(self, question: str) -> tuple[str, Lang]:
        """The question as it is searched, and the language it is in."""
        question = small_georgian(question)
        if self.is_georgian(question):
            return self.to_georgian(question), "ka"
        return question, language_of(question)

    def is_georgian(self, question: str) -> bool:
        if _GEORGIAN_WORD.search(question):
            return False
        hints = _NOT_A_HINT.sub(" ", question)
        words = [w for w in _latin_words([hints]) if w not in self._names]
        score = sum(self._typed.word(w) - self._english.word(w) for w in words)
        score -= _KNOWN_IN_ENGLISH * sum(w in self._english_words for w in words)
        return score > (_SURE_FROM_ONE_WORD if len(words) == 1 else 0)

    def to_georgian(self, question: str) -> str:
        def replace(match: re.Match[str]) -> str:
            if match["term"]:
                return match[0]
            return self._spell(match[0]) if match["ending"] else self._word(match[0])

        return _TO_READ.sub(replace, question)

    def _word(self, typed: str) -> str:
        word = typed.lower()
        if word in self._names:
            return typed
        if word in self._english_words and self._english.word(word) > self._typed.word(word):
            return typed
        return self._spell(word)

    def _spell(self, word: str) -> str:
        # Every spelling so far that ends at each place in the word, likeliest first.
        ends: list[list[tuple[float, str]]] = [[(0.0, "")], *([] for _ in word)]
        for start in range(len(word)):
            for score, before in sorted(ends[start], reverse=True)[:_BEAM]:
                for end in range(start + 1, min(start + _LONGEST, len(word)) + 1):
                    typed = word[start:end]
                    for letter in MEANS.get(typed, ()):
                        habit = 0 if _TYPED[letter][0] == typed else _RARER_WAY
                        chance = self._georgian.next(before, letter)
                        ends[end].append((score + chance + habit, before + letter))
        whole = [(score + self._georgian.next(text, "$"), text) for score, text in ends[-1]]
        return max(whole)[1]
