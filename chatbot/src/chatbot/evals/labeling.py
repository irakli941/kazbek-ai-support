"""A page to say, answer by answer, whether the sources back it. Part 3 checks its judges on this.

uv run label-answers      then open http://localhost:8312
"""

import logging
import threading
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from chatbot.core.passages import Lang
from chatbot.evals.questions import HERE, read_lines
from chatbot.evals.scoring import kappa

PORT = 8312
PAGE = "page"


class Source(BaseModel):
    title: str
    text: str


class Item(BaseModel):
    """One answer to label, with the label of the first pass."""

    id: str
    lang: Lang
    question: str
    answer: str
    sources: list[Source]
    first: bool
    why: str


class Label(BaseModel):
    id: str
    backed: bool
    kept_as: str = PAGE  # the page never shows the reference labels, so they can't lead


class Shown(BaseModel):
    """What the page gets. The first label only comes after the page's own, so it can't lead."""

    id: str
    lang: Lang
    question: str
    answer: str
    sources: list[Source]
    backed: bool | None = None
    first: bool | None = None
    why: str | None = None


class Labels:
    def __init__(self, items: Path, saved: Path) -> None:
        self._items = [Item.model_validate_json(line) for line in read_lines(items)]
        self._saved = saved
        self._lock = threading.Lock()
        kept = map(Label.model_validate_json, read_lines(saved))
        self._labels = {(label.id, label.kept_as): label for label in kept}

    def shown(self) -> list[Shown]:
        return [self._show(item) for item in self._items]

    def _show(self, item: Item) -> Shown:
        label = self._labels.get((item.id, PAGE))
        if label is None:
            return Shown(**item.model_dump(exclude={"first", "why"}))
        return Shown(**item.model_dump(), backed=label.backed)

    def pairs(self) -> dict[str, list[tuple[bool, bool]]]:
        """The reference labels and the page's, each beside the first pass."""
        first = {item.id: item.first for item in self._items}
        pairs: dict[str, list[tuple[bool, bool]]] = {}
        for label in self._labels.values():
            if label.id in first:
                pairs.setdefault(label.kept_as, []).append((label.backed, first[label.id]))
        return pairs

    def save(self, label: Label) -> Shown:
        item = next((item for item in self._items if item.id == label.id), None)
        if item is None:
            raise LookupError(label.id)
        with self._lock:
            self._labels[label.id, label.kept_as] = label
            kept = "".join(one.model_dump_json() + "\n" for one in self._labels.values())
            new = self._saved.with_suffix(".new")
            new.write_text(kept, encoding="utf-8")
            new.replace(self._saved)
        return self._show(item)


def create_app(labels: Labels) -> FastAPI:
    app = FastAPI(title="Labels")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

    @app.get("/")
    def page() -> FileResponse:
        return FileResponse(Path(__file__).parent / "labeling.html")

    @app.get("/api/items")
    def items() -> list[Shown]:
        return labels.shown()

    @app.post("/api/labels")
    def save(label: Label) -> Shown:
        try:
            return labels.save(label)
        except LookupError as error:
            raise HTTPException(404, "there is no such answer") from error

    return app


def main() -> None:
    logging.basicConfig(level=logging.WARNING)
    labels = Labels(HERE / "to_label.jsonl", HERE / "labels.jsonl")
    for name, pairs in labels.pairs().items():
        same = sum(theirs == first for theirs, first in pairs)
        print(
            f"{name}: {len(pairs)} labeled, {same} as in the first pass, kappa {kappa(pairs):.2f}"
        )
    print(f"Open http://localhost:{PORT}  (stop with Ctrl+C, every answer is saved as you go)")
    uvicorn.run(create_app(labels), host="127.0.0.1", port=PORT, log_level="warning")
