"""The prompts we compared, and the judge's."""

from collections.abc import Callable, Sequence

from chatbot.core.answers import NOT_IN_PAGES, Prompt, ask_with_rules, since_the_comparison
from chatbot.core.passages import Lang, Passage


def ask_plainly(question: str, passages: Sequence[Passage], lang: Lang) -> Prompt:
    """The short prompt most tutorials use, with only what the reply check needs."""
    numbered = "\n\n".join(f"[{n}] {passage.text}" for n, passage in enumerate(passages, start=1))
    language = {"en": "English", "ka": "Georgian"}[lang]
    system = (
        f"Answer the question in {language} using the numbered context, and cite it like [1]. "
        f"If the context doesn't have the answer, reply {NOT_IN_PAGES}.\n\nContext:\n\n{numbered}"
    )
    return Prompt(system, question)


def ask_as_compared(question: str, passages: Sequence[Passage], lang: Lang) -> Prompt:
    """What the seven models were compared with. The live chat has had more rules since."""
    prompt = ask_with_rules(question, passages, lang)
    return Prompt(prompt.system.replace(since_the_comparison(lang), "", 1), question)


def judge_prompt(answer: str, passages: Sequence[str]) -> Prompt:
    sources = "\n\n".join(f"[{n}] {text}" for n, text in enumerate(passages, start=1))
    system = f"""You check whether an answer is backed by its sources. The answer and the sources
may be in different languages; compare the meaning.

Go through each claim in the answer. A claim is unsupported when the sources don't say it, or say
something else. Rounding, rewording and leaving things out are fine.

Reply with JSON only: {{"unsupported": ["each unsupported claim, in English"]}}. When every claim
is backed, reply {{"unsupported": []}}.

Sources:

{sources}"""
    return Prompt(system, f"The answer to check:\n\n{answer}")


PROMPTS: dict[str, Callable[[str, Sequence[Passage], Lang], Prompt]] = {
    "rules": ask_as_compared,
    "plain": ask_plainly,
    "careful": ask_with_rules,  # the live chat's
}
