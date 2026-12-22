"""Rankings are lists of positions, best first."""

from collections import defaultdict
from collections.abc import Sequence


def best_first(scores: Sequence[float]) -> list[int]:
    """Positions with a score above zero. Equal scores keep the shop's own order."""
    ranked = sorted(range(len(scores)), key=lambda i: -scores[i])
    return [i for i in ranked if scores[i] > 0]


def fuse(rankings: Sequence[Sequence[int]], k: int = 60) -> list[int]:
    """Reciprocal rank fusion (Cormack and others, 2009).

    It looks only at positions, because a BM25 score and a cosine can't be added up.
    """
    points: defaultdict[int, float] = defaultdict(float)
    for ranking in rankings:
        for place, item in enumerate(ranking, start=1):
            points[item] += 1 / (k + place)
    return sorted(points, key=lambda item: (-points[item], item))
