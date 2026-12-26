"""Add your own host by subclassing ``Host``.

The moody host flips a coin each round: heads he plays fair like the classic host,
tails he is devious and offers a switch only when you already have the car.

Run from the project root:  PYTHONPATH=src python3 examples/custom_host.py
"""

from collections import defaultdict
from fractions import Fraction

from montyhall import ClassicHost, DeviousHost, Game, Host, simulate, solve


class MoodyHost(Host):
    name = "moody"
    summary = "classic on heads, devious on tails"
    moods = (ClassicHost(), DeviousHost())

    def distribution(self, game, car, pick):
        mixed = defaultdict(Fraction)
        for mood in self.moods:
            for action, p in mood.distribution(game, car, pick).items():
                mixed[action] += p / len(self.moods)
        return mixed

    def act(self, game, car, pick, rng):
        return rng.choice(self.moods).act(game, car, pick, rng)


if __name__ == "__main__":
    game, host = Game(), MoodyHost()
    exact, tally = solve(game, host), simulate(game, host, rounds=200_000)
    low, high = tally.switch_interval()
    print(f"exact:     switching wins {exact.switch} of the rounds where it is offered")
    print(f"simulated: {tally.switch_rate:.4f}, 95% interval [{low:.4f}, {high:.4f}]")
    print(f"verdict:   {exact.verdict}")
