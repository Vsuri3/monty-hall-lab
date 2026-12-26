"""Command line interface: ``python -m montyhall <command>``."""

from __future__ import annotations

import argparse
from os import cpu_count
from pathlib import Path
from random import Random
from time import perf_counter
from typing import Optional, Sequence

from . import __version__
from .charts import write_figures
from .exact import posterior, solve
from .hosts import HOSTS, ClassicHost, Game
from .simulate import simulate
from .stats import z_score


def _report(args: argparse.Namespace) -> None:
    game = Game(args.doors, args.opened)
    names = [args.host] if args.host else list(HOSTS)
    print(f"\n{game.doors} doors, host opens {game.opened}. "
          f"{args.rounds:,} rounds per host, seed {args.seed}.\n")
    header = (f"{'host':<11}{'offered':>9}{'stay':>9}{'switch':>9}"
              f"{'simulated switch (95% CI)':>31}{'z':>7}  best move")
    print(header)
    print("-" * len(header))

    started = perf_counter()
    for name in names:
        host = HOSTS[name]
        try:
            exact = solve(game, host)
        except ValueError as error:
            if args.host:
                raise
            print(f"{name:<11}skipped: {error}")
            continue
        tally = simulate(game, host, args.rounds, args.seed, args.workers)
        if not tally.decisions:
            print(f"{name:<11}no round reached a decision; try more --rounds")
            continue
        low, high = tally.switch_interval()
        z = z_score(tally.switch_wins, tally.decisions, float(exact.switch))
        measured = f"{tally.switch_rate:.4f} [{low:.4f}, {high:.4f}]"
        print(f"{name:<11}{str(exact.decision):>9}{str(exact.stay):>9}{str(exact.switch):>9}"
              f"{measured:>31}{z:>+7.2f}  {exact.verdict}")
    print(f"\nFinished in {perf_counter() - started:.1f}s. "
          "stay and switch are exact; z is the gap in standard errors.")


def _bayes(args: argparse.Namespace) -> None:
    game, host = Game(args.doors, len(args.saw)), HOSTS[args.host]
    pick, saw = args.pick - 1, tuple(d - 1 for d in args.saw)
    doors = range(game.doors)
    if pick not in doors or any(d not in doors for d in saw):
        raise ValueError(f"doors are numbered 1 to {game.doors}")
    beliefs = posterior(game, host, pick, saw)
    opened = ", ".join(str(d) for d in args.saw)
    print(f"\nYou picked door {args.pick}. The {host.name} host opened {opened} "
          "and offered a switch.\n")
    for door, p in beliefs.items():
        note = "your pick" if door == pick else "open" if door in saw else ""
        print(f"  door {door + 1:<3} {str(p):>7}  {'█' * round(float(p) * 30):<30} {note}")


def _play(args: argparse.Namespace) -> None:
    game, host, rng = Game(), ClassicHost(), Random()
    record = {"stay": [0, 0], "switch": [0, 0]}
    print("\nPick a door. Enter q to quit.")
    while True:
        answer = input("\nDoor (1-3): ").strip().lower()
        if answer == "q":
            break
        if answer not in {"1", "2", "3"}:
            print("Please enter 1, 2 or 3.")
            continue
        pick, car = int(answer) - 1, rng.randrange(3)
        opened = host.act(game, car, pick, rng).opened[0]
        other = next(d for d in game.others(pick) if d != opened)
        choice = input(f"Door {opened + 1} hides a goat. Switch to door {other + 1}? (y/n): ")
        move = "switch" if choice.strip().lower().startswith("y") else "stay"
        won = (other if move == "switch" else pick) == car
        record[move][0] += won
        record[move][1] += 1
        print("You won the car!" if won else f"A goat. The car was behind door {car + 1}.")
        print("  ".join(f"{m}: {w}/{n}" for m, (w, n) in record.items()))


def _figures(args: argparse.Namespace) -> None:
    for path in write_figures(args.out, args.seed, args.workers):
        print(f"wrote {path}")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="montyhall", description="The Monty Hall problem, solved exactly and simulated.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    running = argparse.ArgumentParser(add_help=False)
    running.add_argument("--seed", type=int, default=2026)
    running.add_argument("--workers", type=int, default=cpu_count() or 1)

    report = commands.add_parser("report", parents=[running], help="compare theory and simulation")
    report.add_argument("--host", choices=HOSTS)
    report.add_argument("--doors", type=int, default=3)
    report.add_argument("--opened", type=int, default=1)
    report.add_argument("--rounds", type=int, default=200_000)
    report.set_defaults(run=_report)

    bayes = commands.add_parser("bayes", help="where is the car, given what you saw?")
    bayes.add_argument("--host", choices=HOSTS, default="classic")
    bayes.add_argument("--doors", type=int, default=3)
    bayes.add_argument("--pick", type=int, default=1, help="your door, counting from 1")
    bayes.add_argument("--saw", type=int, nargs="+", default=[3], help="doors the host opened")
    bayes.set_defaults(run=_bayes)

    figures = commands.add_parser("figures", parents=[running], help="regenerate the SVG charts")
    figures.add_argument("--out", type=Path, default=Path("docs/figures"))
    figures.set_defaults(run=_figures)

    commands.add_parser("play", help="play in the terminal").set_defaults(run=_play)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        args.run(args)
    except ValueError as error:
        parser.error(str(error))
    except (EOFError, KeyboardInterrupt):
        print()
    return 0
