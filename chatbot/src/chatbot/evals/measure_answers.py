"""Asks the test questions and saves every answer, then prints the table.

uv run python -m chatbot.evals.measure_answers dev --hosted gemini-3.5-flash-lite --prompts rules
uv run python -m chatbot.evals.measure_answers dev --hosted gemini-3.5-flash-lite
uv run python -m chatbot.evals.measure_answers dev --judge gemini-3.8-flash
uv run python -m chatbot.evals.measure_answers dev

A run picks up where it stopped: questions already in its file are not asked again, unless the
question, the prompt, the shop or another setting has changed since. It ends with 75 when a limit
stopped it, and each `USED` line says what it asked for (ADR 0017).
"""

import argparse
import functools
import hashlib
import itertools
import json
import sys
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, ValidationError

from chatbot.core.answers import rewrite_question
from chatbot.core.passages import Passage
from chatbot.evals.grading import GRADING, saved_answers, saved_grades, sheet_id
from chatbot.evals.live_pages import EmbedAll, live_pages, remembering
from chatbot.evals.prompts import PROMPTS, judge_prompt
from chatbot.evals.questions import GROUPS, HERE, Question, load_questions, read_lines
from chatbot.evals.scoring import SavedAnswer, Verdict, is_right, score_answers
from chatbot.services.assistant import Assistant, Search
from chatbot.services.chat_models import BadReplyError, ChatModel, ModelError
from chatbot.services.pack_live import embed
from chatbot.services.settings import Settings
from chatbot.services.shop import latin_reader, load_shop

RESULTS = HERE / "results"
TRIES = 8
TIMES = "times"  # answers asked only to compare speed: they are never scored
STOPPED = 75  # a limit stopped the run: start it again later
PATIENCE = 60  # seconds for one answer. The live chat gives up at 12, and a run must see how slow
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


def measured(settings: Settings, names: Sequence[str]) -> list[ChatModel]:
    models = map(settings.hosted, names)
    return [replace(model, timeout=max(PATIENCE, model.timeout)) for model in models]


def patiently[T](ask: Callable[[], T], hung: list[float] | None = None) -> T:
    """Waits out a busy model. Never swaps it for another: a result belongs to one model.
    `hung` gets the seconds of each try that never finished."""
    for attempt in range(TRIES):
        try:
            return ask()
        except ModelError as error:
            if hung is not None:
                hung.append(error.hung)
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


def fingerprint(
    model: ChatModel,
    prompt: str,
    shop: Sequence[Passage],
) -> str:
    """Starts with the shop's own hash, because the judge needs to know just that."""
    ask = PROMPTS[prompt]
    parts = [
        (model.name, sorted(model.options.items()), 0),  # the 0 and "live" keep saved answers valid
        (ask("?", shop[:1], "en"), ask("?", shop[:1], "ka"), rewrite_question("?", "ka")),
        "live",
    ]
    return f"{_hash(*shop)}.{_hash(*parts)}"


def marks(
    questions: Sequence[Question], settings: str, found: Mapping[str, Sequence[str]]
) -> dict[str, str]:
    """What each answer depends on. `found` is the pages the live search finds, by question."""
    return {q.id: f"{settings}.{_hash(q.question, *found.get(q.id, ()))}" for q in questions}


def _hung_before(file: Path, key: str) -> list[float]:
    known: dict[str, float] = json.loads(file.read_bytes()) if file.exists() else {}
    return [known[key]] if key in known else []


def collect(
    assistant: Assistant,
    questions: Sequence[Question],
    path: Path,
    settings: Mapping[str, str],
    used: Used,
) -> None:
    saved = {name: a for name, a in read(path).items() if a.settings == settings.get(name)}
    today = datetime.now(UTC).date().isoformat()
    unanswered = path.with_suffix(".hung")  # what the question a run stopped at had waited
    for question in questions:
        if question.id in saved:
            continue
        key = settings[question.id]
        started, hung = time.perf_counter(), _hung_before(unanswered, key)
        try:
            answer = patiently(functools.partial(assistant.ask, question.question), hung)
        except BadReplyError as error:
            unanswered.unlink(missing_ok=True)
            used.add(error.prompt_tokens, error.completion_tokens)
            saved[question.id] = SavedAnswer(
                id=question.id,
                date=today,
                settings=settings[question.id],
                kind="failed",
                text="",
                raw=str(error),
                sources=[],
                sections=[],
                seconds=time.perf_counter() - started,
            )
            write(path, saved)
            continue
        except ModelError:
            if any(hung):
                unanswered.parent.mkdir(parents=True, exist_ok=True)
                unanswered.write_text(json.dumps({key: sum(hung)}), "utf-8")
            raise
        unanswered.unlink(missing_ok=True)
        checked, reply = answer.checked, answer.reply
        for call in answer.calls:
            used.add(call.prompt_tokens, call.completion_tokens)
        saved[question.id] = SavedAnswer(
            id=question.id,
            date=today,
            settings=settings[question.id],
            kind=checked.kind,
            text=checked.text,
            raw=reply.text if reply else "",
            sources=[f"{p.lang}/{p.id}" for p in checked.sources],
            sections=[list(p.sections) for p in checked.sources],
            # The model's own time with the tries that hung, not the waits for a busy one.
            seconds=sum(hung) + sum(call.seconds for call in answer.calls)
            or time.perf_counter() - started,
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
    """The models that answered every question, with the prompt and the search of the live chat. An
    answer is scored once: what is right changes with the shop's pages, and an old answer was right
    about the old ones.

    Once a split has grades, they decide, and a model with an answer nobody graded is left out: a
    grade and the word check can't be compared (docs/decisions.md)."""
    grades = saved_grades(split, GRADING)
    questions = {q.id: q for q in load_questions() if q.split == split}
    file = RESULTS / f"{split}-scores.jsonl"
    scored = {
        (line.model, line.question, line.date, line.seconds): line.right
        for line in map(Scored.model_validate_json, read_lines(file))
    }

    def right(model: str, answer: SavedAnswer) -> bool:
        if grades:
            return grades[sheet_id(model, answer)].good
        before = scored.get((model, answer.id, answer.date, round(answer.seconds, 3)))
        return is_right(questions[answer.id], answer) if before is None else before

    whole = {
        model: asked
        for model, answers in saved_answers(split, RESULTS).items()
        if len(asked := [a for a in answers if a.id in questions]) == len(questions)
        and (not grades or all(sheet_id(model, a) in grades for a in asked))
    }
    lines = [
        Scored(
            model=model,
            question=answer.id,
            group=questions[answer.id].group,
            right=right(model, answer),
            seconds=round(answer.seconds, 3),
            prompt_tokens=answer.prompt_tokens,
            completion_tokens=answer.completion_tokens,
            date=answer.date,
        ).model_dump_json()
        for model, answers in whole.items()
        for answer in answers
    ]
    if lines:  # no model is through yet: the last scores stay
        file.write_text("\n".join(lines) + "\n", "utf-8")


def embedding(settings: Settings) -> EmbedAll:
    return remembering(lambda texts: patiently(lambda: embed(texts, settings)), settings.cache_dir)


def _searching(
    shop: Sequence[Passage], questions: Sequence[Question], settings: Settings
) -> tuple[Search, Mapping[str, Sequence[str]]]:
    return live_pages(shop, questions, latin_reader(shop), embedding(settings))


@dataclass(frozen=True, slots=True)
class Run:
    """One model with one prompt, and the file its answers go to."""

    assistant: Assistant
    path: Path
    marks: Mapping[str, str]


def in_turns(
    runs: Sequence[Run], questions: Sequence[Question], used: Used, pause: float
) -> Iterator[tuple[Run, ModelError]]:
    """Every model answers a question before any answers the next, and another one starts each time.
    A busy quarter of an hour at a host then slows them all, not the one that was measured in it.
    `pause` keeps to a visitor's pace. Gives each model that had to stop, and why."""
    left = list(runs)
    for at, question in enumerate(questions):
        first = at % len(left) if left else 0
        for run in left[first:] + left[:first]:
            before = read(run.path).get(question.id)
            if before and before.settings == run.marks[question.id]:
                continue
            time.sleep(pause)
            try:
                collect(run.assistant, [question], run.path, run.marks, used)
            except ModelError as error:
                left.remove(run)
                yield run, error


def one_by_one(
    runs: Sequence[Run], questions: Sequence[Question], used: Used
) -> Iterator[tuple[Run, ModelError]]:
    for run in runs:
        try:
            collect(run.assistant, questions, run.path, run.marks, used)
        except ModelError as error:  # the other models still get their turn
            yield run, error


def sample(questions: Sequence[Question], each: int) -> list[Question]:
    """The same number from every language group, spread over the whole list."""
    groups = [[q for q in questions if q.group == group] for group in GROUPS]
    spread = [group[:: max(1, len(group) // each)][:each] for group in groups]
    return [q for of in zip(*spread, strict=True) for q in of]


def _measure(
    chosen: argparse.Namespace, settings: Settings, shop: Sequence[Passage], used: Used
) -> Iterator[ModelError]:
    """Asks every model named, and gives what stopped each one that didn't finish."""
    questions = [q for q in load_questions() if q.split == chosen.split]
    latin = latin_reader(shop)
    try:
        search, found = _searching(shop, questions, settings)
    except ModelError as error:
        print(f"no search, run it again to carry on: {error}")
        yield error
        return
    folder = RESULTS / (TIMES if chosen.times else chosen.split)
    runs = [
        Run(
            Assistant(search, [model], latin, prompt=PROMPTS[name]),
            folder / f"{model.name.rsplit('/', 1)[-1]}, {name}, live search.jsonl",
            marks(questions, fingerprint(model, name, shop), found),
        )
        for model, name in itertools.product(measured(settings, chosen.hosted), chosen.prompts)
    ]
    if chosen.times:
        questions = sample(questions, chosen.times)
    stopped = (
        one_by_one(runs, questions, used)
        if chosen.in_turns is None
        else in_turns(runs, questions, used, chosen.in_turns)
    )
    for run, why in stopped:
        print(f"{run.path.stem} stopped, run it again to carry on: {why}")
        yield why


def main() -> None:
    arguments = argparse.ArgumentParser()
    arguments.add_argument("split", choices=["dev", "test"])
    arguments.add_argument("--hosted", nargs="*", default=[], metavar="MODEL")
    arguments.add_argument("--prompts", nargs="*", default=["rules"], choices=PROMPTS)
    arguments.add_argument("--judge", metavar="HOSTED_MODEL")
    arguments.add_argument("--in-turns", type=float, metavar="PAUSE", help="seconds between calls")
    arguments.add_argument("--times", type=int, default=0, metavar="N", help="N a group, for speed")
    chosen = arguments.parse_args()
    settings = Settings()
    folder = RESULTS / chosen.split
    shop = load_shop(settings.store_dir)
    used = Used()
    errors = list(_measure(chosen, settings, shop, used)) if chosen.hosted else []
    if chosen.judge:
        texts = {f"{p.lang}/{p.id}": p.searchable for p in shop}
        try:
            for path in sorted(folder.glob("*.jsonl")):
                judge(settings.hosted(chosen.judge), path, texts, _hash(*shop), used)
        except ModelError as error:
            errors.append(error)
            print(f"the judge stopped, run it again to carry on: {error}")
    print("\n".join(table(chosen.split)))
    save_scores(chosen.split)
    print(used)
    if errors:
        broke = any(error.retry_after is None for error in errors)
        sys.exit(1 if broke else STOPPED)


if __name__ == "__main__":
    main()
