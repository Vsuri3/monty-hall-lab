"""Dependency-free SVG charts.

Every number drawn here comes straight from the solver or the simulator, so running
``python -m montyhall figures`` regenerates the README images from scratch.
"""

from __future__ import annotations

from math import log10, sqrt
from pathlib import Path
from typing import List, Sequence, Tuple
from xml.sax.saxutils import escape

from .exact import classic_formula, solve
from .hosts import HOSTS, ClassicHost, Game
from .simulate import convergence, simulate

SURFACE, INK, MUTED = "#ffffff", "#191919", "#666666"
GRID, AXIS = "#e7e7e7", "#c2c2c2"
BLUE, ORANGE = "#257de0", "#f47230"
RAMP = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced",
        "#257de0", "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]

Point = Tuple[float, float]


class Canvas:
    """A minimal SVG builder: just the marks these charts need."""

    def __init__(self, width: int, height: int, title: str, subtitle: str) -> None:
        self.width, self.height, self.title = width, height, title
        self.parts: List[str] = []
        self.text(32, 40, title, size=19, weight=600)
        self.text(32, 63, subtitle, size=13, fill=MUTED)

    def text(self, x: float, y: float, body: str, size: int = 12, fill: str = INK,
             anchor: str = "start", weight: int = 400) -> None:
        self.parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{escape(body)}</text>'
        )

    def line(self, a: Point, b: Point, stroke: str = GRID, width: float = 1,
             dash: str = "") -> None:
        dashed = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(
            f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" '
            f'stroke="{stroke}" stroke-width="{width}"{dashed}/>'
        )

    def path(self, points: Sequence[Point], stroke: str) -> None:
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points)
        self.parts.append(
            f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="2" '
            'stroke-linejoin="round" stroke-linecap="round"/>'
        )

    def area(self, points: Sequence[Point], fill: str) -> None:
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        self.parts.append(f'<polygon points="{d}" fill="{fill}" fill-opacity="0.12"/>')

    def rect(self, x: float, y: float, w: float, h: float, fill: str, radius: int = 0) -> None:
        self.parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'fill="{fill}" rx="{radius}"/>'
        )

    def bar(self, x: float, y: float, w: float, h: float, fill: str) -> None:
        """A horizontal bar, square at the baseline and rounded at the data end."""
        r = min(4.0, w)
        self.parts.append(
            f'<path d="M{x:.1f},{y:.1f} h{w - r:.1f} q{r},0 {r},{r} v{h - 2 * r:.1f} '
            f'q0,{r} -{r},{r} h-{w - r:.1f} z" fill="{fill}"/>'
        )

    def dot(self, x: float, y: float, fill: str) -> None:
        self.parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{fill}" '
            f'stroke="{SURFACE}" stroke-width="2"/>'
        )

    def render(self) -> str:
        body = "\n  ".join(self.parts)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" '
            f'role="img" aria-label="{escape(self.title)}" '
            'font-family="system-ui, -apple-system, Segoe UI, sans-serif">\n'
            f'  <rect width="{self.width}" height="{self.height}" fill="{SURFACE}"/>\n'
            f"  {body}\n</svg>\n"
        )


def convergence_chart(rounds: int = 100_000, seed: int = 2026) -> str:
    """Running win rates closing in on 1/3 and 2/3 as rounds accumulate."""
    game, host = Game(), ClassicHost()
    exact = solve(game, host)
    start, decades = 10, log10(rounds) - 1
    steps = [round(start * 10 ** (decades * i / 220)) for i in range(221)]
    history = convergence(game, host, steps, seed)

    c = Canvas(860, 440, "Luck fades, and 2/3 is what remains",
               f"Win rate so far in one run of {rounds:,} rounds, classic host. "
               "Shading: where 95% of runs should fall.")
    left, right, top, bottom = 72, 700, 92, 376

    def x(n: float) -> float:
        return left + (right - left) * (log10(n) - 1) / decades

    def y(p: float) -> float:
        return bottom - (bottom - top) * p

    for tick in (0, 0.25, 0.5, 0.75, 1):
        c.line((left, y(tick)), (right, y(tick)), AXIS if tick == 0 else GRID)
        c.text(left - 10, y(tick) + 4, f"{tick:.0%}", fill=MUTED, anchor="end")
    for power in range(1, int(log10(rounds)) + 1):
        c.text(x(10 ** power), bottom + 22, f"{10 ** power:,}", fill=MUTED, anchor="middle")
    c.text((left + right) / 2, bottom + 46, "Rounds played (log scale)", fill=MUTED,
           anchor="middle")

    series = (("Switch", exact.switch, BLUE, [t.switch_rate for _, t in history]),
              ("Stay", exact.stay, ORANGE, [t.stay_rate for _, t in history]))
    for name, truth, colour, rates in series:
        p = float(truth)
        band = [1.96 * sqrt(p * (1 - p) / n) for n, _ in history]
        upper = [(x(n), y(min(1, p + b))) for (n, _), b in zip(history, band)]
        lower = [(x(n), y(max(0, p - b))) for (n, _), b in zip(history, band)]
        c.area(upper + lower[::-1], colour)
        c.line((left, y(p)), (right, y(p)), MUTED, 1.5, "6 4")
        c.path([(x(n), y(rate)) for (n, _), rate in zip(history, rates)], colour)
        c.dot(right, y(rates[-1]), colour)
        c.text(right + 14, y(p) - 2, f"{name} {rates[-1]:.1%}", size=14, weight=600)
        c.text(right + 14, y(p) + 15, f"exact value {truth}", fill=MUTED)
    return c.render()


def hosts_chart(rounds: int = 200_000, seed: int = 2026, workers: int = 1) -> str:
    """The same doors, five hosts, and very different answers."""
    game = Game()
    c = Canvas(860, 400, "The right answer depends on the host",
               f"How often switching wins once it is offered. {rounds:,} simulated rounds per host.")
    left, right, top, row = 420, 780, 100, 50
    bottom = top + row * len(HOSTS)

    for tick in (0, 0.25, 0.5, 0.75, 1):
        gx = left + (right - left) * tick
        c.line((gx, top - 8), (gx, bottom), AXIS if tick == 0 else GRID)
        c.text(gx, bottom + 20, f"{tick:.0%}", fill=MUTED, anchor="middle")

    for i, host in enumerate(HOSTS.values()):
        truth = solve(game, host)
        rate = simulate(game, host, rounds, seed, workers).switch_rate
        mid = top + row * i + row / 2 - 4
        c.text(32, mid - 2, f"{host.name.capitalize()} (exact: {truth.switch})", size=14,
               weight=600)
        c.text(32, mid + 15, host.summary, fill=MUTED)
        width = (right - left) * rate
        if width:
            c.bar(left, mid - 10, width, 20, BLUE)
        c.text(left + width + 8, mid + 5, f"{rate:.1%}", size=13, weight=600)

    half = left + (right - left) / 2
    c.line((half, top - 8), (half, bottom), MUTED, 1.5, "6 4")
    c.text(half, top - 14, "Coin flip 50%", fill=MUTED, anchor="middle")
    return c.render()


def doors_chart(largest: int = 12) -> str:
    """Switching's win probability for every board up to ``largest`` doors."""
    c = Canvas(860, 560, "Every opened door makes switching stronger",
               "Exact chance that switching wins against the classic host, by size of board.")
    left, top, width, height = 104, 100, 70, 36

    for doors in range(3, largest + 1):
        gy = top + (doors - 3) * height
        c.text(left - 14, gy + height / 2 + 4, str(doors), fill=MUTED, anchor="end")
        for opened in range(1, doors - 1):
            p = float(classic_formula(Game(doors, opened))[1])
            step = min(len(RAMP) - 1, int(p * len(RAMP)))
            gx = left + (opened - 1) * width
            c.rect(gx, gy, width - 2, height - 2, RAMP[step], 3)
            c.text(gx + width / 2 - 1, gy + height / 2 + 4, f"{p:.0%}",
                   fill="#ffffff" if step >= 7 else "#0b0b0b", anchor="middle")

    bottom = top + (largest - 2) * height
    for opened in range(1, largest - 1):
        c.text(left + (opened - 0.5) * width - 1, bottom + 18, str(opened), fill=MUTED,
               anchor="middle")
    c.text(left + (largest - 2) * width / 2, bottom + 44, "Doors the host opens", fill=MUTED,
           anchor="middle")
    c.text(32, top - 12, "Doors in the game", fill=MUTED)
    return c.render()


def write_figures(folder: Path, seed: int = 2026, workers: int = 1) -> List[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    figures = {
        "convergence.svg": convergence_chart(seed=seed),
        "hosts.svg": hosts_chart(seed=seed, workers=workers),
        "doors.svg": doors_chart(),
    }
    written = []
    for name, svg in figures.items():
        path = folder / name
        path.write_text(svg, encoding="utf-8")
        written.append(path)
    return written
