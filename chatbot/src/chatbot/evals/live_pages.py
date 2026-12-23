"""The live chat's own search, run from here, so that a model is measured on what the demo reads."""

import json
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from chatbot.core.latin import LatinGeorgian
from chatbot.core.passages import Passage
from chatbot.evals.questions import Question
from chatbot.services.assistant import Search
from chatbot.services.chat_models import ModelError
from chatbot.services.live import EMBEDDER, Vector, fingerprint, live_search, unpack_vectors
from chatbot.services.pack_live import LIVE, Vectors

type EmbedAll = Callable[[Sequence[str]], Sequence[Vector]]


def remembering(embed: EmbedAll, folder: Path) -> EmbedAll:
    """Each question's vector is made once and kept, so every model reads the same passages."""
    file = folder / f"questions-{EMBEDDER.rsplit('/', 1)[-1]}.json"

    def vectors(texts: Sequence[str]) -> list[Vector]:
        known: dict[str, Vector] = json.loads(file.read_bytes()) if file.exists() else {}
        if new := [text for text in dict.fromkeys(texts) if text not in known]:
            known |= zip(new, map(list, embed(new)), strict=True)
            folder.mkdir(parents=True, exist_ok=True)
            unfinished = file.with_suffix(".new")
            unfinished.write_text(json.dumps(known, ensure_ascii=False), "utf-8")
            unfinished.replace(file)
        return [known[text] for text in texts]

    return vectors


def live_pages(
    shop: Sequence[Passage],
    questions: Sequence[Question],
    latin: LatinGeorgian,
    embed: EmbedAll,
    file: Path = LIVE / "vectors.json",
) -> tuple[Search, Mapping[str, Sequence[str]]]:
    """The search, and the passages it finds for each question, by the question's id."""
    saved = Vectors.model_validate_json(file.read_bytes())
    if (saved.fingerprint, saved.model) != (fingerprint(shop), EMBEDDER):
        message = "The page vectors are old: run `python -m chatbot.services.pack_live` first."
        raise ModelError(message)  # no wait helps: the run ends as broken, with nothing used
    read = {question.id: latin.read(question.question) for question in questions}
    texts = [text for text, _ in read.values()]
    asked = dict(zip(texts, embed(texts), strict=True))
    search = live_search(shop, unpack_vectors(saved.packed, saved.count), asked.__getitem__)
    return search, {
        name: [hit.passage.id for hit in search(text, lang)] for name, (text, lang) in read.items()
    }
