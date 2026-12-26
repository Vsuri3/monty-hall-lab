<p align="center"><img src="docs/figures/banner.svg" alt="Monty Hall Lab. The host opens door 3 to show a goat, then door 2 opens to show the car." width="100%"></p>

[![tests](https://github.com/Vsuri3/monty-hall-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/Vsuri3/monty-hall-lab/actions/workflows/ci.yml)

You pick one of three doors. The host opens another, shows you a goat, and asks if you want to switch. **Should you?**

Usually yes: switching wins **2/3** of the time. But that answer depends on *how the host decides which door to open*, a detail most versions of the puzzle leave out. Change the host and the right answer can be anything from "always switch" to "never switch", even when what you see on stage is identical.

This project solves the problem exactly for five kinds of host, then checks each answer by simulation. It is pure Python with **no dependencies**.

![How often switching wins against each of the five hosts](docs/figures/hosts.svg)

## Why I made this

This was inspired by an episode of *Brooklyn Nine-Nine* where the characters argue over the Monty Hall problem. I had been thinking about the puzzle since I was a kid, and I finally wanted to simulate it and see the answer for myself. It's my starter project before stepping up to larger and bigger things.

## Try it

You need Python 3.9 or newer.

```bash
git clone https://github.com/Vsuri3/monty-hall-lab.git
cd monty-hall-lab
python3 -m pip install .
python3 -m montyhall report
```

```text
host         offered     stay   switch      simulated switch (95% CI)      z  best move
---------------------------------------------------------------------------------------
classic            1      1/3      2/3        0.6662 [0.6641, 0.6682]  -0.48  switch
biased             1      1/3      2/3        0.6656 [0.6635, 0.6677]  -1.02  switch
forgetful        2/3      1/2      1/2        0.4989 [0.4962, 0.5016]  -0.81  indifferent
devious          1/3        1        0        0.0000 [0.0000, 0.0001]  +0.00  stay
generous         2/3        0        1        1.0000 [1.0000, 1.0000]  +0.00  switch
```

The fractions are exact. The interval comes from 200,000 simulated rounds per host, and `z` is the gap between the two in standard errors.

If your Python scripts folder is on your `PATH`, plain `montyhall` works too:

| Command | What it does |
|---|---|
| `montyhall report --doors 100 --opened 98 --host classic` | Compare theory and simulation on any board |
| `montyhall bayes --host biased --pick 1 --saw 2` | Work out where the car is from what you saw |
| `montyhall play` | Play in the terminal and keep score |
| `montyhall figures` | Rebuild every chart in this README |

There is also a **playable version with a live simulator**: open [`docs/index.html`](docs/index.html) in a browser after cloning.

## The reasoning in one minute

1. Your first pick is right 1 time in 3. Staying wins exactly then, so staying wins **1/3**.
2. If your first pick was wrong, which happens 2 times in 3, the host must open the *other* goat. The door he leaves closed is the car.
3. So switching wins whenever your first pick was wrong: **2/3**.

"Two doors left, so 50/50" fails because the two doors are not equally informed. The host was forced to avoid the car, but he was never going to open yours.

![Running win rates settling at 2/3 for switching and 1/3 for staying](docs/figures/convergence.svg)

## Assumptions, and what breaks without them

| Assumption | If it fails |
|---|---|
| The car is placed at random and you pick independently of it | Some doors are better first picks than others |
| The host knows where the car is and never reveals it | **Forgetful** host: switching wins 1/2 |
| The host always offers the switch | **Devious** host: 0. **Generous** host: 1 |
| With two goats to choose from, the host picks evenly | **Biased** host: still 2/3 overall, but the opened door becomes a clue |

[**docs/MATH.md**](docs/MATH.md) has the full derivations: Bayes' theorem, the formula for any number of doors, each host in turn, and how far to trust a simulation.

## How it works

```text
src/montyhall/
├── hosts.py      each host's rules, written twice: as exact probabilities and as behaviour
├── exact.py      walks the whole game tree in exact fractions; Bayesian posteriors
├── simulate.py   seeded, parallel Monte Carlo engine
├── stats.py      Wilson intervals, z-scores, sample sizes
├── charts.py     draws the SVG charts from scratch
└── cli.py        command line interface
```

**Two independent routes to each answer.** The solver reads a host's probability table. The simulator makes the host act, by looking behind doors and shuffling, and never sees that table. A mistake in either one shows up as a disagreement, and the tests fail.

**Exact means exact.** The solver uses Python's `Fraction`, so 2/3 is `2/3`, not `0.6666666666666666`.

**Reproducible at any speed.** Work is split into fixed chunks, each with its own random stream derived from the seed. One worker and eight workers give identical results.

**Easy to extend.** A new host is one small class. [`examples/custom_host.py`](examples/custom_host.py) adds a host who flips a coin between playing fair and being devious. For him, switching wins exactly 1/2.

## Tests

```bash
python3 -m unittest discover -s tests
```

They compare the solver with known answers and closed-form results, the simulator with the solver, and each host's behaviour with its probability table.

In VS Code, <kbd>Cmd/Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>B</kbd> runs the report, and *Tasks: Run Task* lists the rest.

## License

[MIT](LICENSE)
