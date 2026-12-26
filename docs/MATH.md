# The mathematics

This page derives every number the code produces, starting from the assumptions.

**Contents:** [Assumptions](#1-assumptions) · [Classic solution](#2-the-classic-solution) · [Bayes' theorem](#3-the-same-answer-from-bayes-theorem) · [Many doors](#4-any-number-of-doors) · [Other hosts](#5-when-the-host-changes) · [Simulation](#6-why-simulation-works-and-how-far-to-trust-it) · [Limits](#7-what-this-does-not-model)

## 1. Assumptions

"Switching wins 2/3 of the time" is not a fact about doors. It follows from these assumptions, and dropping some of them changes the answer.

| # | Assumption | What happens without it |
|---|---|---|
| A1 | The car is equally likely to be behind each door. | You should start with the *least* likely door, then switch. |
| A2 | Your first pick is independent of where the car is. | Inside information raises the value of staying. |
| A3 | The host knows where the car is and never reveals it. | Switching drops to 1/2 (the **forgetful** host). |
| A4 | The host always opens a door and always offers a switch. | Anything from 0 to 1 is possible (**devious**, **generous**). |
| A5 | With two goats to choose from, the host picks evenly. | The average stays 2/3, but individual rounds become clues (**biased**). |
| A6 | You want the car, not the goat. | Stay. |

A1 can be guaranteed by the player. If you pick your first door at random, your chance of being right is 1/3 however the car was placed.

## 2. The classic solution

Let $W_{\text{stay}}$ and $W_{\text{switch}}$ be the events that each strategy wins.

Staying wins exactly when the first pick was right, so

$$P(W_{\text{stay}}) = \frac{1}{3}.$$

By A3 and A4, a goat is always removed and one other door is left. If your first pick was wrong, that door must hide the car. Exactly one strategy wins every round:

$$P(W_{\text{switch}}) = 1 - P(W_{\text{stay}}) = \frac{2}{3}.$$

The tempting mistake is to say "two doors are left, so it is 50/50". Two possibilities need not be equally likely. The host's choice was constrained by the car's position, so the door he *avoided* carries information.

## 3. The same answer from Bayes' theorem

Say you pick door 1 and the host opens door 3. Let $C_i$ mean "the car is behind door $i$" and $H_3$ mean "the host opens door 3". The likelihoods come from the host's rules:

$$P(H_3 \mid C_1) = \tfrac12, \qquad P(H_3 \mid C_2) = 1, \qquad P(H_3 \mid C_3) = 0.$$

Therefore

$$P(C_2 \mid H_3) = \frac{1 \cdot \frac13}{\frac12 \cdot \frac13 + 1 \cdot \frac13 + 0 \cdot \frac13} = \frac{2}{3}.$$

If the car is behind door 2 the host *had* to open door 3. If it is behind door 1 he only did so half the time. What you saw is twice as likely under $C_2$, so the odds become 2 to 1.

`posterior()` in [`exact.py`](../src/montyhall/exact.py) does this calculation for any host and any board.

## 4. Any number of doors

With $n$ doors, of which the host opens $k$ goats ($1 \le k \le n-2$), your first pick stays right with probability $1/n$. The other $(n-1)/n$ is shared evenly by the $n-k-1$ doors that are still closed:

$$P(W_{\text{stay}}) = \frac1n, \qquad P(W_{\text{switch}}) = \frac{n-1}{n\,(n-k-1)}.$$

**Switching is always better.** The ratio of the two is

$$\frac{P(W_{\text{switch}})}{P(W_{\text{stay}})} = \frac{n-1}{n-k-1} > 1 \quad \text{for every } k \ge 1.$$

With 100 doors and 98 opened, switching wins 99% of the time. Many people find this version obvious, and it is the same argument.

![Chance that switching wins, by number of doors and doors opened](figures/doors.svg)

The tests check this closed form against full enumeration of the game tree, using exact fractions.

## 5. When the host changes

All results below are conditional on being offered a switch with no car on show.

### Forgetful: 1/2

The host opens one of the other two doors blindly. The three equally likely cases for your first pick are:

| First pick | Host reveals | Probability | Result |
|---|---|---|---|
| car | goat | $1/3$ | staying wins |
| goat | goat | $2/3 \cdot 1/2 = 1/3$ | switching wins |
| goat | car | $2/3 \cdot 1/2 = 1/3$ | void |

Conditioning on the first two rows leaves 1/2 each. The player sees *exactly the same thing* as in the classic game, a goat behind an opened door, yet the right answer differs. The evidence is not just what was revealed but the process that revealed it.

In general, every closed door has probability $1/(n-k)$.

### Biased: 2/3 on average, but not every round

When both other doors hide goats, let the host open the higher-numbered one with probability $q$. Having picked door 1:

$$P(C_2 \mid H_3) = \frac{1}{1+q}, \qquad P(C_3 \mid H_2) = \frac{1}{2-q}.$$

At $q = 1$ these are $1/2$ and $1$: seeing door 2 open is proof that the car is behind door 3. Both are at least $1/2$ for every $q$, so **switching is never worse than staying**. Averaging over which door is opened,

$$\frac{1+q}{3} \cdot \frac{1}{1+q} + \frac{2-q}{3} \cdot \frac{1}{2-q} = \frac13 + \frac13 = \frac23,$$

so the bias cancels out overall.

### Devious and generous: 0 and 1

If a switch is offered only when your first pick is right, the offer itself proves you have the car. If it is offered only when you are wrong, it proves you do not. Conditioning on an offer that depends on the answer is a form of selection bias.

![How often switching wins against each host](figures/hosts.svg)

## 6. Why simulation works, and how far to trust it

Each round gives an outcome $X_i \in \{0, 1\}$ with mean $p$. By the law of large numbers the observed win rate $\hat p = \frac1N \sum X_i$ converges to $p$. By the central limit theorem its error is about

$$\text{SE}(\hat p) = \sqrt{\frac{p(1-p)}{N}}.$$

Precision grows with the *square root* of the work, so one more correct digit costs 100 times as many rounds. For 95% confidence of being within one percentage point of any unknown $p$, you need about $1.96^2 \cdot 0.25 / 0.01^2 \approx 9{,}604$ rounds.

![Win rates converging to 2/3 and 1/3](figures/convergence.svg)

**Choice of interval.** The usual $\hat p \pm 1.96\,\text{SE}$ has zero width when $\hat p$ is 0 or 1, which really happens with the devious and generous hosts. The code uses the Wilson score interval, which does not have that problem.

**Paired strategies.** Both strategies are scored on the same rounds. In the classic three-door game their results are perfect opposites, so the estimated *difference* $\hat p_{\text{switch}} - \hat p_{\text{stay}} = 2\hat p_{\text{switch}} - 1$ has variance $4p(1-p)/N$. Treating the two as independent would give $2p(1-p)/N$, half the true value.

**What a simulation can prove.** Nothing, on its own. Agreement shows that the program matches the algebra, not that the assumptions are right. A simulation of the forgetful host is just as precise, and answers a different question. That is why this project solves each host twice, with two separate implementations, and spends so much space on assumptions.

## 7. What this does not model

- **A strategic host.** Each host follows a fixed rule. A host who adapts to the player calls for game theory.
- **Not knowing the host.** The hosts here are known in advance. With an unknown host you need a prior over protocols; [`custom_host.py`](../examples/custom_host.py) solves one such mixture.
- **Several decisions.** The player chooses once, after all $k$ doors are open.
- **True randomness.** Python's Mersenne Twister is pseudo-random. That is ample for this, but not for cryptography.

## Further reading

- S. Selvin, "A Problem in Probability", *The American Statistician* 29(1), 1975. The original statement of the puzzle.
- M. vos Savant, "Ask Marilyn", *Parade*, 1990. The column that made it famous.
- J. S. Rosenthal, "Monty Hall, Monty Fall, Monty Crawl", *Math Horizons* 16(1), 2008. The forgetful and biased hosts.
