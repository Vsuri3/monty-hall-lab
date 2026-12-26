import unittest
from xml.etree import ElementTree

from montyhall import HOSTS, Game, convergence, simulate, solve
from montyhall import trials_for_margin, wilson_interval, z_score
from montyhall.charts import convergence_chart, doors_chart, hosts_chart


class Simulation(unittest.TestCase):
    def test_simulation_agrees_with_theory(self):
        """Within 4 standard errors, for every host. The seed is fixed, so never flaky."""
        for host in HOSTS.values():
            with self.subTest(host=host.name):
                exact, tally = solve(Game(), host), simulate(Game(), host, 60_000)
                for wins, p in ((tally.stay_wins, exact.stay), (tally.switch_wins, exact.switch)):
                    self.assertLess(abs(z_score(wins, tally.decisions, float(p))), 4)
                self.assertLess(
                    abs(z_score(tally.decisions, tally.rounds, float(exact.decision))), 4)

    def test_larger_board(self):
        game, host = Game(10, 4), HOSTS["classic"]
        tally = simulate(game, host, 60_000)
        p = float(solve(game, host).switch)
        self.assertLess(abs(z_score(tally.switch_wins, tally.decisions, p)), 4)

    def test_worker_count_does_not_change_the_answer(self):
        host = HOSTS["classic"]
        self.assertEqual(simulate(Game(), host, 120_000, workers=1),
                         simulate(Game(), host, 120_000, workers=3))

    def test_seeds_matter(self):
        host = HOSTS["classic"]
        self.assertEqual(simulate(Game(), host, 5_000, seed=1), simulate(Game(), host, 5_000, seed=1))
        self.assertNotEqual(simulate(Game(), host, 5_000, seed=1),
                            simulate(Game(), host, 5_000, seed=2))

    def test_with_three_doors_exactly_one_strategy_wins(self):
        tally = simulate(Game(), HOSTS["classic"], 5_000)
        self.assertEqual(tally.stay_wins + tally.switch_wins, tally.decisions)

    def test_convergence_history(self):
        history = convergence(Game(), HOSTS["classic"], [10, 100, 1_000])
        self.assertEqual([n for n, _ in history], [10, 100, 1_000])
        self.assertTrue(all(tally.rounds == n for n, tally in history))


class Statistics(unittest.TestCase):
    def test_wilson_interval_reference_value(self):
        low, high = wilson_interval(8, 10)
        self.assertAlmostEqual(low, 0.4902, places=4)
        self.assertAlmostEqual(high, 0.9433, places=4)

    def test_wilson_interval_has_width_at_the_extremes(self):
        self.assertGreater(wilson_interval(0, 50).high, 0)
        self.assertLess(wilson_interval(50, 50).low, 1)

    def test_trials_for_margin(self):
        self.assertEqual(trials_for_margin(0.01), 9_604)


class Charts(unittest.TestCase):
    def test_charts_are_well_formed(self):
        for svg in (convergence_chart(1_000), hosts_chart(1_000), doors_chart(6)):
            self.assertTrue(ElementTree.fromstring(svg).tag.endswith("svg"))


if __name__ == "__main__":
    unittest.main()
