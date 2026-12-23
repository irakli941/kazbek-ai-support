"""A blind sheet of the saved answers to grade, and the table of the grades.

uv run python -m chatbot.evals.grading sheet test     writes what is still to grade
uv run python -m chatbot.evals.grading table test     grades beside the exact checks, by model

The sheet has no model names and is in an order that says nothing about them; the key is a file
of its own. Each grade is one line in the grades file, so grading can stop anywhere:
the next sheet leaves out what is graded (docs/runbooks/grade-the-answers.md).
"""

import argparse
import hashlib
from collections import defaultdict
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from chatbot.evals.questions import GROUPS, HERE, Question, load_questions, read_lines
from chatbot.evals.scoring import COMPARED, SavedAnswer, Share, is_right
from chatbot.services.settings import Settings
from chatbot.services.shop import load_shop

GRADING = HERE / "grading"
RESULTS = HERE / "results"
Grade = Literal["right", "partly", "wrong", "right_refusal", "wrong_refusal", "no_answer"]
_GOOD: frozenset[Grade] = frozenset({"right", "right_refusal"})


class ToGrade(BaseModel):
    """All the sheet shows of one answer."""

    id: str
    group: str  # en, ka, or latin: Georgian typed in Latin letters
    question: str
    expected_facts: list[str]
    where_the_answer_is: list[str]  # the shop's passages that hold it; none when the shop has none
    passages_the_answer_named: list[str]
    answer: str


class Key(BaseModel):
    id: str
    model: str
    question: str


class Graded(BaseModel):
    id: str
    grade: Grade
    backed: bool  # every claim in the answer is in the passages shown
    same_language: bool  # the answer is in the language of the question
    why: str

    @property
    def good(self) -> bool:
        return self.grade in _GOOD


def sheet_id(model: str, answer: SavedAnswer) -> str:
    """Sorting by it shuffles the sheet, the same way every time, whatever is added later.

    The answer's words are in it, so an answer that was asked again and changed needs a new grade.
    """
    return hashlib.sha256(f"{model}\n{answer.id}\n{answer.text}".encode()).hexdigest()[:12]


def _passages(names: list[str], texts: Mapping[str, str]) -> list[str]:
    return [texts[name] for name in names if name in texts]


def sheet(
    answers: Mapping[str, list[SavedAnswer]],
    questions: Mapping[str, Question],
    texts: Mapping[str, str],
) -> tuple[list[ToGrade], list[Key]]:
    items, key = [], []
    for model, saved in answers.items():
        for answer in saved:
            if (question := questions.get(answer.id)) is None:
                continue
            one = sheet_id(model, answer)
            key.append(Key(id=one, model=model, question=answer.id))
            # A page that exists only in English is where a Georgian answer is, too.
            there = [
                next((n for n in (f"{question.lang}/{s}", f"en/{s}") if n in texts), "")
                for s in question.sections
            ]
            items.append(
                ToGrade(
                    id=one,
                    group=question.group,
                    question=question.question,
                    expected_facts=question.facts,
                    where_the_answer_is=_passages(there, texts),
                    passages_the_answer_named=_passages(answer.sources, texts),
                    answer=answer.text if answer.kind != "failed" else "",
                )
            )
    return sorted(items, key=lambda item: item.id), sorted(key, key=lambda item: item.id)


def table(
    answers: Mapping[str, list[SavedAnswer]],
    questions: Mapping[str, Question],
    grades: Mapping[str, Graded],
) -> Iterator[str]:
    yield "| Model | Language | Graded | Right | Partly | Wrong | Backed | The exact check agrees |"
    yield "|---|---|---|---|---|---|---|---|"
    unfinished = []
    for model, saved in answers.items():
        pairs = [(questions[a.id], a) for a in saved if a.id in questions]
        missing = sum(sheet_id(model, a) not in grades for _, a in pairs)
        if missing:
            unfinished.append(f"{model}: {missing} of {len(pairs)} answers have no grade")
        for group in GROUPS:
            seen = [
                (grades[one], is_right(q, a))
                for q, a in pairs
                if q.group == group and (one := sheet_id(model, a)) in grades
            ]
            count: dict[str, int] = defaultdict(int)
            for graded, _ in seen:
                count["right" if graded.good else graded.grade] += 1
            wrong = count["wrong"] + count["wrong_refusal"] + count["no_answer"]
            yield (
                f"| {model} | {group} | {len(seen)} | {Share(count['right'], len(seen))} "
                f"| {Share(count['partly'], len(seen))} | {Share(wrong, len(seen))} "
                f"| {Share(sum(g.backed for g, _ in seen), len(seen))} "
                f"| {Share(sum(g.good == exact for g, exact in seen), len(seen))} |"
            )
    yield from ("", "NOT FINISHED, don't report:", *unfinished) if unfinished else ()


def saved_answers(split: str, results: Path = RESULTS) -> dict[str, list[SavedAnswer]]:
    """The answers of the model comparison, by the model its file is named after."""
    return {
        path.stem.removesuffix(COMPARED): [
            SavedAnswer.model_validate_json(line) for line in read_lines(path)
        ]
        for path in sorted((results / split).glob(f"*{COMPARED}.jsonl"))
    }


def saved_grades(split: str, folder: Path = GRADING) -> dict[str, Graded]:
    lines = read_lines(folder / f"{split}-grades.jsonl")
    return {one.id: one for one in map(Graded.model_validate_json, lines)}


def _write(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"{line}\n" for line in lines), "utf-8")


def main() -> None:
    arguments = argparse.ArgumentParser()
    arguments.add_argument("what", choices=["sheet", "table"])
    arguments.add_argument("split", choices=["dev", "test"])
    chosen = arguments.parse_args()
    questions = {q.id: q for q in load_questions() if q.split == chosen.split}
    answers, grades = saved_answers(chosen.split), saved_grades(chosen.split)
    if chosen.what == "table":
        print("\n".join(table(answers, questions, grades)))
        return
    texts = {f"{p.lang}/{p.id}": p.searchable for p in load_shop(Settings().store_dir)}
    items, key = sheet(answers, questions, texts)
    left = [item.model_dump_json() for item in items if item.id not in grades]
    _write(GRADING / f"{chosen.split}-sheet.jsonl", left)
    _write(GRADING / f"{chosen.split}-key.jsonl", [one.model_dump_json() for one in key])
    print(f"{len(left)} answers to grade of {len(items)}, from {len(answers)} models")


if __name__ == "__main__":
    main()
