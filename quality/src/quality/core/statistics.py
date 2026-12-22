"""How sure a number from few cases can be."""

import random
from collections.abc import Sequence
from dataclasses import dataclass
from math import ceil, sqrt

_Z = 1.96  # 95%


@dataclass(frozen=True, slots=True)
class Share:
    hits: int
    of: int

    @property
    def value(self) -> float | None:
        return self.hits / self.of if self.of else None

    @property
    def interval(self) -> tuple[float, float]:
        """Wilson's 95% interval."""
        if not self.of:
            return 0, 1
        share, spread = self.hits / self.of, _Z * _Z / self.of
        middle = (share + spread / 2) / (1 + spread)
        reach = _Z / (1 + spread) * sqrt(share * (1 - share) / self.of + spread / (4 * self.of))
        return min(share, max(0, middle - reach)), max(share, min(1, middle + reach))

    def __str__(self) -> str:
        if not self.of:
            return "-"
        low, high = self.interval
        return (
            f"{self.hits}/{self.of} = {self.hits / self.of:.0%} ({low * 100:.0f}-{high * 100:.0f})"
        )


type Pair = tuple[bool, bool]  # the judge's verdict, the label


def kappa(pairs: Sequence[Pair]) -> float:
    """Cohen's kappa: agreement beyond what chance alone would give."""
    if not pairs:
        return 0
    same = sum(one == other for one, other in pairs) / len(pairs)
    yes_one, yes_other = (sum(pair[side] for pair in pairs) / len(pairs) for side in (0, 1))
    chance = yes_one * yes_other + (1 - yes_one) * (1 - yes_other)
    return 1.0 if chance == 1 else (same - chance) / (1 - chance)


def kappa_interval(pairs: Sequence[Pair], draws: int = 2000) -> tuple[float, float]:
    """95% bootstrap interval. The seed is fixed, so a saved table can be made again."""
    chance = random.Random(0)  # noqa: S311 - statistics, not a secret
    found = sorted(kappa(chance.choices(pairs, k=len(pairs))) for _ in range(draws))
    return found[int(draws * 0.025)], found[int(draws * 0.975)]


def percentile(values: Sequence[float], share: float) -> float:
    """The nearest-rank percentile: always a value that really happened."""
    ordered = sorted(values)
    return ordered[max(0, ceil(share * len(ordered)) - 1)]
