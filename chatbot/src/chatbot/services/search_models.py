"""The models that search: they run on this machine, and load once."""

import hashlib
import threading
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
from numpy.typing import NDArray
from sentence_transformers import CrossEncoder, SentenceTransformer

type Vectors = NDArray[np.float32]

# Loading or running two models at once on the GPU of a Mac crashes now and then.
_ONE_AT_A_TIME = threading.Lock()


@dataclass(frozen=True, slots=True)
class ModelChoice:
    repo: str
    revision: str  # a commit, so a changed model can't change our numbers
    before_question: str = ""
    before_passage: str = ""


def _device() -> str:
    return "mps" if torch.backends.mps.is_available() else "cpu"


def _precision() -> dict[str, object]:
    """Half precision on a GPU: half the memory and the same scores. A CPU is slow at it."""
    return {"dtype": torch.float32 if _device() == "cpu" else torch.float16}


class Embedder:
    def __init__(self, choice: ModelChoice, cache: Path) -> None:
        self._choice = choice
        self._cache = cache
        with _ONE_AT_A_TIME:
            self._model = SentenceTransformer(
                choice.repo,
                revision=choice.revision,
                device=_device(),
                model_kwargs=_precision(),
            )

    def _encode(self, texts: list[str]) -> Vectors:
        with _ONE_AT_A_TIME:
            vectors = self._model.encode(
                texts, normalize_embeddings=True, batch_size=16, show_progress_bar=False
            )
        return np.asarray(vectors, dtype=np.float32)

    def question(self, text: str) -> Vectors:
        vector: Vectors = self._encode([self._choice.before_question + text])[0]
        return vector

    def passages(self, texts: Sequence[str]) -> Vectors:
        """Cached by the texts and the model together, so an old file can never be the wrong one."""
        prepared = [self._choice.before_passage + text for text in texts]
        key = hashlib.sha256("\0".join([str(self._choice), *prepared]).encode()).hexdigest()[:24]
        file = self._cache / f"{key}.npy"
        if file.exists():
            saved: Vectors = np.load(file)
            return saved
        vectors = self._encode(prepared)
        self._cache.mkdir(parents=True, exist_ok=True)
        unfinished = file.with_suffix(f".{threading.get_ident()}.tmp.npy")
        np.save(unfinished, vectors)
        unfinished.replace(file)
        return vectors


class Reranker:
    def __init__(self, choice: ModelChoice) -> None:
        with _ONE_AT_A_TIME:
            self._model = CrossEncoder(
                choice.repo,
                revision=choice.revision,
                device=_device(),
                max_length=512,
                model_kwargs=_precision(),
            )

    def scores(self, question: str, texts: Sequence[str]) -> list[float]:
        """From 0, unrelated, to 1, answers it."""
        if not texts:
            return []
        with _ONE_AT_A_TIME:
            scores = self._model.predict(
                [(question, text) for text in texts],
                activation_fn=torch.nn.Sigmoid(),
                batch_size=16,
                show_progress_bar=False,
            )
        return [float(score) for score in scores]
