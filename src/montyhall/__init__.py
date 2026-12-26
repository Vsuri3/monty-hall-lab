"""Monty Hall Lab: the Monty Hall problem, solved exactly and checked by simulation."""

from .exact import Solution, classic_formula, posterior, solve
from .hosts import (
    HOSTS,
    Action,
    BiasedHost,
    ClassicHost,
    DeviousHost,
    ForgetfulHost,
    Game,
    GenerousHost,
    Host,
)
from .simulate import Tally, convergence, simulate
from .stats import trials_for_margin, wilson_interval, z_score

__version__ = "1.0.0"

__all__ = [
    "HOSTS",
    "Action",
    "BiasedHost",
    "ClassicHost",
    "DeviousHost",
    "ForgetfulHost",
    "Game",
    "GenerousHost",
    "Host",
    "Solution",
    "Tally",
    "classic_formula",
    "convergence",
    "posterior",
    "simulate",
    "solve",
    "trials_for_margin",
    "wilson_interval",
    "z_score",
]
