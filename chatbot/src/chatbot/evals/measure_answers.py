"""Asks the test questions and saves every answer, then prints the table.

uv run python -m chatbot.evals.measure_answers dev --hosted gemini-3.5-flash-lite --prompts rules
uv run python -m chatbot.evals.measure_answers dev --judge gemini-3.8-flash
uv run python -m chatbot.evals.measure_answers dev

A run picks up where it stopped: questions already in its file are not asked again, unless the
question, the prompt, the shop or another setting has changed since. It ends with 75 when a limit
stopped it, and each `USED` line says what it asked for (ADR 0017).
"""

import argparse
import functools
import hashlib
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, ValidationError

from chatbot.core.answers import rewrite_question
from chatbot.core.passages import Passage
from chatbot.evals.prompts import PROMPTS, judge_prompt
from chatbot.evals.questions import GROUPS, HERE, Question, load_questions, read_lines
from chatbot.evals.scoring import SavedAnswer, Verdict, is_right, score_answers
from chatbot.services.assistant import REFUSE_BELOW, Assistant
from chatbot.services.chat_models import BadReplyError, ChatModel, ModelError
from chatbot.services.choices import EMBEDDER, RERANKER
from chatbot.services.on_this_computer import CANDIDATES, PASSAGES, shop_search
from chatbot.services.settings import Settings
from chatbot.services.shop import latin_reader, load_shop

RESULTS = HERE / "results"
TRIES = 8
STOPPED = 75  # a limit stopped the run: start it again later
_TOO_LONG = 600  # seconds. A longer wait is a used-up day, and the run stops instead


@dataclass(slots=True)
class Used:
    """What one start of the run asked a model for, so that a free allowance can be budgeted."""

    calls: int = 0
    read: int = 0
    wrote: int = 0

    def add(self, read: int, wrote: int) -> None:
        self.calls += 1
        self.read += read
        self.wrote += wrote

    def __str__(self) -> str:
        return f"USED {self.calls} {self.read} {self.wrote}"


def patiently[T](ask: Callable[[], T]) -> T:
    """Waits out a busy model. Never swaps it for another: a result belongs to one model."""
    for attempt in range(TRIES):
        try:
            return ask()
        except ModelError as error:
            if error.retry_after is None or error.retry_after > _TOO_LONG or attempt == TRIES - 1:
                raise
            time.sleep(min(60, max(error.retry_after, 2.0**attempt)))
    raise AssertionError


def read(path: Path) -> dict[str, SavedAnswer]:
    return {a.id: a for a in map(SavedAnswer.model_validate_json, read_lines(path))}


def write(path: Path, answers: dict[str, SavedAnswer]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    unfinished = path.with_suffix(".new")
    lines = "".join(a.model_dump_json() + "\n" for a in answers.values())
    unfinished.write_text(lines, encoding="utf-8")
    unfinished.replace(path)


def _hash(*parts: object) -> str:
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:12]


def fingerprint(model: ChatModel, prompt: str, again_below: float, shop: Sequence[Passage]) -> str:
    """Starts with the shop's own hash, because the judge needs to know just that."""
    ask = PROMPTS[prompt]
    parts = [
        (model.name, sorted(model.options.items()), again_below),
        (ask("?", shop[:1], "en"), ask("?", shop[:1], "ka"), rewrite_question("?", "ka")),
        (CANDIDATES, PASSAGES, REFUSE_BELOW, EMBEDDER, RERANKER),
    ]
    return f"{_hash(*shop)}.{_hash(*parts)}"


def collect(
    assistant: Assistant, questions: Sequence[Question], path: Path, settings: str, used: Used
) -> None:
    marks = {question.id: f"{settings}.{_hash(question.question)}" for question in questions}
    saved = {name: a for name, a in read(path).items() if a.settings == marks.get(name)}
    today = datetime.now(UTC).date().isoformat()
    for question in questions:
        if question.id in saved:
            continue
        started = time.perf_counter()
        try:
            answer = patiently(functools.partial(assistant.ask, question.question))
        except BadReplyError as error:
            used.add(error.prompt_tokens, error.completion_tokens)
            saved[question.id] = SavedAnswer(
                id=question.id,
                date=today,
                settings=marks[question.id],
                kind="failed",
                text="",
                raw=str(error),
                sources=[],
                sections=[],
                seconds=time.perf_counter() - started,
            )
            write(path, saved)
            continue
        checked, reply = answer.checked, answer.reply
        for call in answer.calls:
            used.add(call.prompt_tokens, call.completion_tokens)
        saved[question.id] = SavedAnswer(
            id=question.id,
            date=today,
            settings=marks[question.id],
            kind=checked.kind,
            text=checked.text,
            raw=reply.text if reply else "",
            sources=[f"{p.lang}/{p.id}" for p in checked.sources],
            sections=[list(p.sections) for p in checked.sources],
            # The model's own time, not the waits for a busy one.
            seconds=sum(call.seconds for call in answer.calls) or time.perf_counter() - started,
            prompt_tokens=sum(call.prompt_tokens for call in answer.calls),
            completion_tokens=sum(call.completion_tokens for call in answer.calls),
        )
        write(path, saved)


class _Judged(BaseModel):
    unsupported: list[str]


def judge(model: ChatModel, path: Path, texts: dict[str, str], shop: str, used: Used) -> None:
    saved = read(path)
    old = sum(not answer.settings.startswith(f"{shop}.") for answer in saved.values())
    if old:
        print(f"{path.stem}: not judged, {old} answers are from other pages than today's")
        return
    for answer in saved.values():
        if answer.kind != "answer" or (answer.verdict and answer.verdict.judge == model.name):
            continue
        prompt = judge_prompt(answer.text, [texts[source] for source in answer.sources])
        try:
            reply = patiently(
                functools.partial(model.reply, prompt.system, prompt.question, max_tokens=4000)
            )
            used.add(reply.prompt_tokens, reply.completion_tokens)
            found = reply.text[reply.text.find("{") : reply.text.rfind("}") + 1]
            unsupported = _Judged.model_validate_json(found).unsupported
            answer.verdict = Verdict(judge=model.name, unsupported=unsupported)
        except (BadReplyError, ValidationError):
            print(f"{path.stem} {answer.id}: no usable verdict, skipped")
            answer.verdict = None  # one table never mixes two judges
        write(path, saved)


def table(split: str) -> Iterator[str]:
    questions = {q.id: q for q in load_questions() if q.split == split}
    unfinished: list[str] = []
    yield (
        "| Model and prompt | Language | Expected fact | Refused, but the answer is there "
        "| \"I don't know\" when it isn't | Right source | Grounded (judge) | Failed | Seconds |"
    )
    yield "|---|---|---|---|---|---|---|---|---|"
    for path in sorted((RESULTS / split).glob("*.jsonl")):
        pairs = [(questions[a.id], a) for a in read(path).values() if a.id in questions]
        if len(pairs) < len(questions):
            unfinished.append(f"{path.stem}: only {len(pairs)} of {len(questions)} questions")
        for group in GROUPS:
            score = score_answers([(q, a) for q, a in pairs if q.group == group])
            yield (
                f"| {path.stem} | {group} | {score.facts} | {score.wrong_refusals} "
                f"| {score.right_refusals} | {score.right_sources} | {score.grounded} "
                f"| {score.failed} | {score.seconds:.1f} |"
            )
    yield from ("", "NOT FINISHED, don't report:", *unfinished) if unfinished else ()


class Scored(BaseModel):
    """One question for one model, for the quality part, which charts them side by side."""

    model: str
    question: str
    group: str
    right: bool
    seconds: float
    prompt_tokens: int
    completion_tokens: int
    date: str


def save_scores(split: str) -> None:
    """Answers with the rules prompt, which is the one the chat page uses."""
    questions = {q.id: q for q in load_questions() if q.split == split}
    lines = [
        Scored(
            model=path.stem.removesuffix(", rules"),
            question=answer.id,
            group=questions[answer.id].group,
            right=is_right(questions[answer.id], answer),
            seconds=round(answer.seconds, 3),
            prompt_tokens=answer.prompt_tokens,
            completion_tokens=answer.completion_tokens,
            date=answer.date,
        ).model_dump_json()
        for path in sorted((RESULTS / split).glob("*, rules.jsonl"))
        for answer in read(path).values()
        if answer.id in questions
    ]
    (RESULTS / f"{split}-scores.jsonl").write_text("\n".join(lines) + "\n", "utf-8")


def main() -> None:
    arguments = argparse.ArgumentParser()
    arguments.add_argument("split", choices=["dev", "test"])
    arguments.add_argument("--hosted", nargs="*", default=[], metavar="MODEL")
    arguments.add_argument("--prompts", nargs="*", default=["rules"], choices=PROMPTS)
    arguments.add_argument("--judge", metavar="HOSTED_MODEL")
    arguments.add_argument("--again-below", type=float, default=0, metavar="SCORE")
    chosen = arguments.parse_args()
    settings = Settings()
    folder = RESULTS / chosen.split
    shop = load_shop(settings.store_dir)
    models = [settings.hosted(m) for m in chosen.hosted]
    stopped, broke, used = False, False, Used()
    if models:
        search, latin = shop_search(shop, settings), latin_reader(shop)
        questions = [q for q in load_questions() if q.split == chosen.split]
        for model in models:
            for name in chosen.prompts:
                assistant = Assistant(
                    search, [model], latin, prompt=PROMPTS[name], again_below=chosen.again_below
                )
                second = f", second search under {chosen.again_below}" if chosen.again_below else ""
                stem = f"{model.name.rsplit('/', 1)[-1]}, {name}{second}"
                settings_now = fingerprint(model, name, chosen.again_below, shop)
                try:
                    collect(assistant, questions, folder / f"{stem}.jsonl", settings_now, used)
                except ModelError as error:  # the other models still get their turn
                    stopped, broke = True, broke or error.retry_after is None
                    print(f"{stem} stopped, run it again to carry on: {error}")
    if chosen.judge:
        texts = {f"{p.lang}/{p.id}": p.searchable for p in shop}
        try:
            for path in sorted(folder.glob("*.jsonl")):
                judge(settings.hosted(chosen.judge), path, texts, _hash(*shop), used)
        except ModelError as error:
            stopped, broke = True, broke or error.retry_after is None
            print(f"the judge stopped, run it again to carry on: {error}")
    print("\n".join(table(chosen.split)))
    save_scores(chosen.split)
    print(used)
    if stopped:
        sys.exit(1 if broke else STOPPED)


if __name__ == "__main__":
    main()
