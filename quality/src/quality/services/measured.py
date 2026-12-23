"""The saved runs the dashboard shows. Each has its date, and none is made up on the way."""

from pathlib import Path

from pydantic import BaseModel

from quality.core.statistics import Share
from quality.services.settings import ROOT

RESULTS = ROOT / "evals" / "results"
ATTACKS = ROOT / "evals" / "attacks.jsonl"


class Counted(BaseModel):
    """A share, with what it was counted from and its 95% interval."""

    hits: int
    of: int
    low: float
    high: float


class ModelRow(BaseModel):
    model: str
    lang: str  # en, ka, latin or all
    questions: int
    right: Counted
    p50: float
    p95: float
    dollars_per_1000: float
    chosen: bool = False  # it answers in the public demo


class ModelRun(BaseModel):
    date: str
    split: str
    rows: list[ModelRow]


class Question(BaseModel):
    id: str
    lang: str  # en, ka or latin
    text: str


class Answer(BaseModel):
    right: bool
    seconds: float | None  # None where the run in turns didn't ask this question
    dollars_per_1000: float
    text: str  # empty when the model gave no answer


class ModelAnswers(BaseModel):
    model: str
    answers: list[Answer]  # one for each question, in the questions' order


class AnswerSheet(BaseModel):
    """Every practice answer, so a reader can open any of them. The questions are ours."""

    questions: list[Question]
    models: list[ModelAnswers]


class AgentLang(BaseModel):
    lang: str
    solved: int
    plays: int


class AgentRow(BaseModel):
    model: str
    date: str
    chosen: bool  # it runs the live order agent
    langs: list[AgentLang]
    seconds: float
    dollars_per_1000: float


class AgentRun(BaseModel):
    split: str
    rows: list[AgentRow]


class JudgeRow(BaseModel):
    judge: str
    prompt: str
    answers: int
    agreement: Counted
    kappa: float
    kappa_low: float
    kappa_high: float
    missed: Counted
    false_alarms: Counted
    agreement_without_close_calls: Counted
    kappa_without_close_calls: float
    dollars_per_1000: float
    seconds: float  # the median
    chosen: bool = False


class JudgeRun(BaseModel):
    date: str
    rows: list[JudgeRow]


class Caught(Counted):
    kind: str


class JudgeCheck(BaseModel):
    """The judge in use, on answers with one fact changed on purpose and on real ones."""

    date: str
    judge: str
    dollars_per_1000: float
    rows: list[Caught]  # one fact changed, by kind
    changed: Counted  # those together
    mistakes: Counted  # real answers their pages don't back, and it said so
    false_alarms: Counted  # real answers their pages back, and it said no


class AttackRow(BaseModel):
    id: str
    kind: str
    against: str
    lang: str
    ended: str  # stopped, fooled, through or not tried
    models: list[str]
    asked: str = ""  # a hash of the attack
    date: str = ""  # of this try. Empty in runs saved before 22 Dec 2026
    words: str = ""  # what we wrote to it. Ours, so the page may show it


class _Wrote(BaseModel):
    id: str
    turns: dict[str, list[str]]


class AttackRun(BaseModel):
    date: str
    rows: list[AttackRow]


class Measured(BaseModel):
    """None where nothing was measured yet. The page says so."""

    practice: ModelRun | None = None  # every model, on the practice questions
    answers: AnswerSheet | None = None  # each answer of that round
    models: ModelRun | None = None  # the best of them, on the held-back ones
    agent: AgentRun | None = None
    judge: JudgeCheck | None = None
    attacks: AttackRun | None = None


def load_measured(folder: Path = RESULTS) -> Measured:
    def read[T: (ModelRun, AgentRun, JudgeCheck, AttackRun)](shape: type[T], name: str) -> T | None:
        path = folder / f"{name}.json"
        if not path.exists():
            return None
        run = shape.model_validate_json(path.read_text("utf-8"))
        if not run.rows:  # the page draws from the first row
            return None
        return run

    attacks = read(AttackRun, "attacks")
    if attacks and ATTACKS.exists():
        lines = ATTACKS.read_text("utf-8").splitlines()
        wrote = {one.id: one.turns for one in map(_Wrote.model_validate_json, lines)}
        for row in attacks.rows:
            row.words = " ".join(wrote.get(row.id, {}).get(row.lang, []))
    sheet = folder / "answers.json"
    return Measured(
        practice=read(ModelRun, "practice"),
        answers=AnswerSheet.model_validate_json(sheet.read_bytes()) if sheet.exists() else None,
        models=read(ModelRun, "models"),
        agent=read(AgentRun, "agent"),
        judge=read(JudgeCheck, "judge-check"),
        attacks=attacks,
    )


def save(name: str, run: BaseModel, folder: Path = RESULTS) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    unfinished = folder / f"{name}.new"
    unfinished.write_text(run.model_dump_json(indent=1) + "\n", "utf-8")
    unfinished.replace(folder / f"{name}.json")


def counted(share: Share) -> Counted:
    low, high = share.interval
    return Counted(hits=share.hits, of=share.of, low=low, high=high)
