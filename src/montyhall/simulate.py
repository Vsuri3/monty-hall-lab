"""A reproducible, parallel Monte Carlo engine.

Work is cut into fixed-size chunks and each chunk owns a random stream derived from
``(seed, chunk index)``. The answer therefore depends on the seed alone: one worker
and sixteen workers give bit-for-bit identical results.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from hashlib import sha256
from random import Random
from typing import List, NamedTuple, Tuple

from .hosts import Game, Host
from .stats import Interval, wilson_interval

CHUNK = 50_000


@dataclass(frozen=True)
class Tally:
    """Counts from a batch of rounds. Tallies add, which makes merging workers trivial."""

    rounds: int = 0
    decisions: int = 0
    stay_wins: int = 0
    switch_wins: int = 0

    def __add__(self, other: "Tally") -> "Tally":
        return Tally(
            self.rounds + other.rounds,
            self.decisions + other.decisions,
            self.stay_wins + other.stay_wins,
            self.switch_wins + other.switch_wins,
        )

    @property
    def stay_rate(self) -> float:
        return self.stay_wins / self.decisions

    @property
    def switch_rate(self) -> float:
        return self.switch_wins / self.decisions

    def stay_interval(self, confidence: float = 0.95) -> Interval:
        return wilson_interval(self.stay_wins, self.decisions, confidence)

    def switch_interval(self, confidence: float = 0.95) -> Interval:
        return wilson_interval(self.switch_wins, self.decisions, confidence)


class _Job(NamedTuple):
    game: Game
    host: Host
    rounds: int
    seed: int
    index: int


def stream(seed: int, index: int) -> Random:
    """An independent generator for chunk ``index``.

    Hashing avoids the correlated streams that adjacent integer seeds can produce.
    """
    digest = sha256(f"{seed}:{index}".encode()).digest()
    return Random(int.from_bytes(digest, "big"))


def play(game: Game, host: Host, rng: Random) -> Tally:
    """Play one round and score *both* strategies on it.

    Stay and switch face the same car, pick and host action, so the two results are
    dependent: with three doors, exactly one of them wins. Their intervals must not be
    combined as if they came from separate experiments (see ``docs/MATH.md``).
    """
    car = rng.randrange(game.doors)
    pick = rng.randrange(game.doors)
    action = host.act(game, car, pick, rng)

    if not action.offer or car in action.opened:
        return Tally(rounds=1)

    closed = [d for d in game.others(pick) if d not in action.opened]
    return Tally(
        rounds=1,
        decisions=1,
        stay_wins=int(pick == car),
        switch_wins=int(rng.choice(closed) == car),
    )


def _run_chunk(job: _Job) -> Tally:
    rng = stream(job.seed, job.index)
    decisions = stay = switch = 0
    for _ in range(job.rounds):
        result = play(job.game, job.host, rng)
        decisions += result.decisions
        stay += result.stay_wins
        switch += result.switch_wins
    return Tally(job.rounds, decisions, stay, switch)


def simulate(
    game: Game, host: Host, rounds: int = 200_000, seed: int = 2026, workers: int = 1
) -> Tally:
    """Play ``rounds`` rounds and return the merged tally."""
    if rounds <= 0:
        raise ValueError("rounds must be positive")
    if workers <= 0:
        raise ValueError("workers must be positive")
    host.validate(game)

    sizes = [CHUNK] * (rounds // CHUNK)
    if rounds % CHUNK:
        sizes.append(rounds % CHUNK)
    jobs = [_Job(game, host, size, seed, i) for i, size in enumerate(sizes)]

    if workers == 1 or len(jobs) == 1:
        return sum(map(_run_chunk, jobs), Tally())
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return sum(pool.map(_run_chunk, jobs), Tally())


def convergence(
    game: Game, host: Host, checkpoints: List[int], seed: int = 2026
) -> List[Tuple[int, Tally]]:
    """The running tally of a single long experiment, sampled at ``checkpoints``."""
    host.validate(game)
    rng = stream(seed, 0)
    running = Tally()
    history = []
    for checkpoint in sorted(set(checkpoints)):
        while running.rounds < checkpoint:
            running += play(game, host, rng)
        history.append((checkpoint, running))
    return history
