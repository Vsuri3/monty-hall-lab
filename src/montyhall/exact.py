"""Exact solutions by enumerating the full probability tree.

Everything uses :class:`fractions.Fraction`, so results are proofs by exhaustion
for a given board, not floating-point approximations: ``2/3`` comes out as ``2/3``.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Dict, Iterator, Tuple

from .hosts import Action, Doors, Game, Host


@dataclass(frozen=True)
class Solution:
    """Win probabilities conditional on being offered a switch with no car exposed."""

    stay: Fraction
    switch: Fraction
    decision: Fraction
    """Probability that a round reaches the stay-or-switch decision at all."""

    @property
    def verdict(self) -> str:
        if self.switch == self.stay:
            return "indifferent"
        return "switch" if self.switch > self.stay else "stay"


def _is_decision(action: Action, car: int) -> bool:
    return action.offer and car not in action.opened


def _branches(game: Game, host: Host) -> Iterator[Tuple[int, int, Action, Fraction]]:
    """Yield every ``(car, pick, action, probability)`` leaf of the game tree."""
    prior = Fraction(1, game.doors * game.doors)
    for car in range(game.doors):
        for pick in range(game.doors):
            for action, p in host.distribution(game, car, pick).items():
                yield car, pick, action, prior * p


def solve(game: Game, host: Host) -> Solution:
    """Exact probability of winning by staying and by switching."""
    host.validate(game)
    decision = stay = switch = Fraction(0)
    unopened_others = game.doors - 1 - game.opened

    for car, pick, action, p in _branches(game, host):
        if not _is_decision(action, car):
            continue
        decision += p
        if car == pick:
            stay += p
        else:
            switch += p / unopened_others

    if not decision:
        raise ValueError("this host never lets the contestant reach a decision")
    return Solution(stay / decision, switch / decision, decision)


def posterior(game: Game, host: Host, pick: int, opened: Doors) -> Dict[int, Fraction]:
    """Bayes' theorem: ``P(car = d | pick, doors opened, switch offered)`` for each door."""
    host.validate(game)
    evidence = Action(tuple(sorted(opened)))
    prior = Fraction(1, game.doors)
    joint = {
        car: Fraction(0)
        if car in evidence.opened
        else prior * host.distribution(game, car, pick).get(evidence, Fraction(0))
        for car in range(game.doors)
    }
    total = sum(joint.values())
    if not total:
        raise ValueError("this host could never produce that observation")
    return {car: p / total for car, p in joint.items()}


def classic_formula(game: Game) -> Tuple[Fraction, Fraction]:
    """Closed form for the classic host, derived in ``docs/MATH.md``.

    Staying keeps the prior ``1/n``. The other ``(n-1)/n`` is shared equally by the
    ``n-k-1`` doors that are still closed.
    """
    n, k = game.doors, game.opened
    return Fraction(1, n), Fraction(n - 1, n * (n - k - 1))
