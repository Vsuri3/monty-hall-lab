"""The small amount of statistics needed to judge a simulation honestly."""

from __future__ import annotations

from math import ceil, sqrt
from statistics import NormalDist
from typing import NamedTuple


class Interval(NamedTuple):
    low: float
    high: float

    def __contains__(self, value: object) -> bool:
        return isinstance(value, (int, float)) and self.low <= value <= self.high


def _critical_value(confidence: float) -> float:
    if not 0 < confidence < 1:
        raise ValueError("confidence must lie strictly between 0 and 1")
    return NormalDist().inv_cdf((1 + confidence) / 2)


def wilson_interval(wins: int, trials: int, confidence: float = 0.95) -> Interval:
    """Wilson score interval for a proportion.

    Preferred to the textbook ``p ± z·sqrt(p(1-p)/n)``, which collapses to zero width
    when every trial wins or loses. That really happens here: against the devious
    host, switching never wins.
    """
    if trials <= 0:
        raise ValueError("an interval needs at least one trial")
    if not 0 <= wins <= trials:
        raise ValueError("wins must lie between 0 and trials")
    z = _critical_value(confidence)
    p = wins / trials
    scale = 1 + z * z / trials
    centre = (p + z * z / (2 * trials)) / scale
    margin = z / scale * sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials))
    low = 0.0 if wins == 0 else centre - margin
    high = 1.0 if wins == trials else centre + margin
    return Interval(max(0.0, low), min(1.0, high))


def z_score(wins: int, trials: int, expected: float) -> float:
    """Standard errors between the observed win rate and ``expected``."""
    error = sqrt(expected * (1 - expected) / trials)
    gap = wins / trials - expected
    if error == 0:
        return 0.0 if gap == 0 else float("inf")
    return gap / error


def trials_for_margin(margin: float, p: float = 0.5, confidence: float = 0.95) -> int:
    """Trials needed for a confidence interval of about ``± margin``."""
    if margin <= 0:
        raise ValueError("margin must be positive")
    return ceil((_critical_value(confidence) / margin) ** 2 * p * (1 - p))
