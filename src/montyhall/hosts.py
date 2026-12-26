"""Host protocols: the hidden variable of the Monty Hall problem.

The puzzle is usually stated as a question about doors, but its answer is decided
by *how the host chooses which door to open*. Each protocol here is written twice:

``distribution``
    The exact probability of every action the host could take. The analytical
    solver in :mod:`montyhall.exact` consumes this.

``act``
    One random action, produced by following the rule the way a person would
    (look behind the doors, shuffle, open some). The simulator consumes this.

The two are deliberately independent: ``act`` never samples from ``distribution``.
If either encoding is wrong, theory and experiment disagree and the tests fail.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from random import Random
from typing import Dict, List, Mapping, Tuple

Doors = Tuple[int, ...]


@dataclass(frozen=True)
class Game:
    """Rules of the board: ``doors`` in total, of which the host opens ``opened``."""

    doors: int = 3
    opened: int = 1

    def __post_init__(self) -> None:
        if self.doors < 3:
            raise ValueError("a game needs at least 3 doors")
        if not 1 <= self.opened <= self.doors - 2:
            raise ValueError(
                f"the host must open between 1 and {self.doors - 2} of {self.doors} "
                "doors, so that at least one door is left to switch to"
            )

    def others(self, pick: int) -> List[int]:
        """Every door except the contestant's."""
        return [d for d in range(self.doors) if d != pick]

    def goats(self, car: int, pick: int) -> List[int]:
        """Doors that hide a goat and were not picked by the contestant."""
        return [d for d in range(self.doors) if d not in (car, pick)]


@dataclass(frozen=True)
class Action:
    """What the contestant sees: the doors opened, and whether a switch is offered."""

    opened: Doors
    offer: bool = True


NO_OFFER = Action(opened=(), offer=False)


class Host(ABC):
    """A rule for responding to the contestant's first pick."""

    name: str = "host"
    summary: str = ""

    def validate(self, game: Game) -> None:
        """Raise ``ValueError`` if this protocol is undefined for ``game``."""

    @abstractmethod
    def distribution(self, game: Game, car: int, pick: int) -> Mapping[Action, Fraction]:
        """Exact probability of each possible action, given the car and the pick."""

    @abstractmethod
    def act(self, game: Game, car: int, pick: int, rng: Random) -> Action:
        """Perform the protocol once."""


def _uniform_subsets(pool: List[int], size: int) -> Dict[Action, Fraction]:
    subsets = list(combinations(pool, size))
    return {Action(s): Fraction(1, len(subsets)) for s in subsets}


class ClassicHost(Host):
    """Knows where the car is, always reveals goats, always offers the switch."""

    name = "classic"
    summary = "knows the car, always reveals a goat, always offers a switch"

    def distribution(self, game: Game, car: int, pick: int) -> Mapping[Action, Fraction]:
        return _uniform_subsets(game.goats(car, pick), game.opened)

    def act(self, game: Game, car: int, pick: int, rng: Random) -> Action:
        return Action(tuple(sorted(rng.sample(game.goats(car, pick), game.opened))))


@dataclass(frozen=True)
class BiasedHost(Host):
    """Like the classic host, but favours the higher-numbered door when free to choose.

    ``bias`` is the probability of opening the higher door when both unpicked doors
    hide goats. ``1/2`` recovers the classic host. Defined for three doors only.
    """

    bias: Fraction = Fraction(1)
    name = "biased"
    summary = "classic, but opens the higher-numbered door whenever it can"

    def __post_init__(self) -> None:
        if not 0 <= self.bias <= 1:
            raise ValueError("bias must lie in [0, 1]")

    def validate(self, game: Game) -> None:
        if game != Game(3, 1):
            raise ValueError("the biased host is only defined for 3 doors, 1 opened")

    def distribution(self, game: Game, car: int, pick: int) -> Mapping[Action, Fraction]:
        goats = game.goats(car, pick)
        if len(goats) == 1:
            return {Action((goats[0],)): Fraction(1)}
        low, high = goats
        bias = Fraction(self.bias)
        weighted = {Action((low,)): 1 - bias, Action((high,)): bias}
        return {action: p for action, p in weighted.items() if p}

    def act(self, game: Game, car: int, pick: int, rng: Random) -> Action:
        goats = game.goats(car, pick)
        if len(goats) == 1:
            return Action((goats[0],))
        return Action((max(goats) if rng.random() < self.bias else min(goats),))


class ForgetfulHost(Host):
    """Has no idea where the car is and opens unpicked doors at random.

    Sometimes this exposes the car. Those rounds are void, and we condition on the
    rounds in which only goats happened to appear. Often called "Monty Fall".
    """

    name = "forgetful"
    summary = "opens doors blindly; rounds that expose the car are void"

    def distribution(self, game: Game, car: int, pick: int) -> Mapping[Action, Fraction]:
        return _uniform_subsets(game.others(pick), game.opened)

    def act(self, game: Game, car: int, pick: int, rng: Random) -> Action:
        return Action(tuple(sorted(rng.sample(game.others(pick), game.opened))))


class DeviousHost(Host):
    """Offers the switch only when the contestant is already on the car."""

    name = "devious"
    summary = "offers a switch only if your first pick is right"

    def distribution(self, game: Game, car: int, pick: int) -> Mapping[Action, Fraction]:
        if pick != car:
            return {NO_OFFER: Fraction(1)}
        return _uniform_subsets(game.goats(car, pick), game.opened)

    def act(self, game: Game, car: int, pick: int, rng: Random) -> Action:
        if pick != car:
            return NO_OFFER
        return Action(tuple(sorted(rng.sample(game.goats(car, pick), game.opened))))


class GenerousHost(Host):
    """Offers the switch only when the contestant's first pick is wrong."""

    name = "generous"
    summary = "offers a switch only if your first pick is wrong"

    def distribution(self, game: Game, car: int, pick: int) -> Mapping[Action, Fraction]:
        if pick == car:
            return {NO_OFFER: Fraction(1)}
        return _uniform_subsets(game.goats(car, pick), game.opened)

    def act(self, game: Game, car: int, pick: int, rng: Random) -> Action:
        if pick == car:
            return NO_OFFER
        return Action(tuple(sorted(rng.sample(game.goats(car, pick), game.opened))))


HOSTS: Dict[str, Host] = {
    host.name: host
    for host in (ClassicHost(), BiasedHost(), ForgetfulHost(), DeviousHost(), GenerousHost())
}
