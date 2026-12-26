import unittest
from collections import Counter
from fractions import Fraction
from random import Random

from montyhall import HOSTS, BiasedHost, Game


class HostProtocols(unittest.TestCase):
    def test_distributions_sum_to_one(self):
        game = Game()
        for host in HOSTS.values():
            for car in range(3):
                for pick in range(3):
                    with self.subTest(host=host.name, car=car, pick=pick):
                        self.assertEqual(sum(host.distribution(game, car, pick).values()), 1)

    def test_act_matches_distribution(self):
        """The two independent encodings of each protocol describe the same host."""
        trials = 20_000
        hosts = [(h, Game()) for h in HOSTS.values()]
        hosts += [(HOSTS["classic"], Game(5, 2)), (HOSTS["forgetful"], Game(5, 2))]
        hosts += [(BiasedHost(Fraction(1, 4)), Game())]
        for host, game in hosts:
            for car, pick in ((0, 0), (1, 0), (2, 1)):
                rng = Random(7)
                seen = Counter(host.act(game, car, pick, rng) for _ in range(trials))
                expected = host.distribution(game, car, pick)
                with self.subTest(host=host, game=game, car=car, pick=pick):
                    self.assertLessEqual(set(seen), set(expected))
                    for action, p in expected.items():
                        self.assertAlmostEqual(seen[action] / trials, float(p), delta=0.02)

    def test_knowing_hosts_never_open_the_car_or_the_pick(self):
        for name in ("classic", "biased", "devious", "generous"):
            for car in range(3):
                for pick in range(3):
                    for action in HOSTS[name].distribution(Game(), car, pick):
                        self.assertNotIn(car, action.opened)
                        self.assertNotIn(pick, action.opened)

    def test_invalid_settings_are_rejected(self):
        for doors, opened in ((2, 1), (3, 0), (3, 2), (10, 9)):
            with self.subTest(doors=doors, opened=opened), self.assertRaises(ValueError):
                Game(doors, opened)
        with self.assertRaises(ValueError):
            BiasedHost(Fraction(3, 2))
        with self.assertRaises(ValueError):
            HOSTS["biased"].validate(Game(4, 1))


if __name__ == "__main__":
    unittest.main()
