import unittest
from fractions import Fraction as F

from montyhall import HOSTS, BiasedHost, ClassicHost, Game, classic_formula, posterior, solve


class ExactSolutions(unittest.TestCase):
    def test_known_answers_for_three_doors(self):
        #            stay     switch   P(decision)
        known = {
            "classic": (F(1, 3), F(2, 3), F(1)),
            "biased": (F(1, 3), F(2, 3), F(1)),
            "forgetful": (F(1, 2), F(1, 2), F(2, 3)),
            "devious": (F(1), F(0), F(1, 3)),
            "generous": (F(0), F(1), F(2, 3)),
        }
        self.assertEqual(set(known), set(HOSTS))
        for name, answer in known.items():
            with self.subTest(host=name):
                s = solve(Game(), HOSTS[name])
                self.assertEqual((s.stay, s.switch, s.decision), answer)

    def test_enumeration_agrees_with_the_closed_form(self):
        for doors in range(3, 9):
            for opened in range(1, doors - 1):
                game = Game(doors, opened)
                with self.subTest(game=game):
                    s = solve(game, ClassicHost())
                    self.assertEqual((s.stay, s.switch), classic_formula(game))

    def test_switching_always_beats_staying_against_the_classic_host(self):
        for doors in range(3, 60):
            for opened in range(1, doors - 1):
                stay, switch = classic_formula(Game(doors, opened))
                self.assertGreater(switch, stay)

    def test_hundred_doors(self):
        self.assertEqual(solve(Game(100, 98), ClassicHost()).switch, F(99, 100))


class Posteriors(unittest.TestCase):
    def test_classic_posterior(self):
        self.assertEqual(posterior(Game(), ClassicHost(), 0, (2,)), {0: F(1, 3), 1: F(2, 3), 2: 0})

    def test_biased_host_leaks_information(self):
        for q in (F(1, 4), F(1, 2), F(3, 4), F(1)):
            with self.subTest(bias=q):
                host = BiasedHost(q)
                self.assertEqual(posterior(Game(), host, 0, (2,))[1], 1 / (1 + q))
                self.assertEqual(posterior(Game(), host, 0, (1,))[2], 1 / (2 - q))

    def test_the_leak_averages_out(self):
        """However biased the host, switching still wins 2/3 of the time overall."""
        for q in (F(0), F(1, 3), F(1)):
            self.assertEqual(solve(Game(), BiasedHost(q)).switch, F(2, 3))

    def test_impossible_observation(self):
        with self.assertRaises(ValueError):
            posterior(Game(), ClassicHost(), 0, (0,))


if __name__ == "__main__":
    unittest.main()
