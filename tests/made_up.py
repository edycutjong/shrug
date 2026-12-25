"""Made-up piles for the engine tests. Every pile comes from a seed, so a failure can be repeated."""

import random
from collections.abc import Callable, Sequence

from shrug.engine.pile import Run

FILES = [f"tests/test_{c}.py" for c in "abcdefghijkl"]
SUITE = [f"{f}::test_{n}" for f in FILES for n in (1, 2, 3)]
Rule = Callable[[str, Sequence[str], set[str], random.Random], bool]


def f(letter: str, n: int = 1) -> str:
    return f"tests/test_{letter}.py::test_{n}"


def execute(order: Sequence[str], rule: Rule, rng: random.Random) -> tuple[tuple[str, bool], ...]:
    """Runs the tests one after the other. The rule sees what ran before and what of it failed."""
    rows: list[tuple[str, bool]] = []
    for i, t in enumerate(order):
        rows.append((t, rule(t, order[:i], {x for x, bad in rows if bad}, rng)))
    return tuple(rows)


def shuffled(rng: random.Random, files: Sequence[str] = FILES) -> list[str]:
    files = rng.sample(files, len(files))
    return [t for name in files for t in SUITE if t.startswith(name)]


def pile(
    n: int, rule: Rule, seed: int = 1, order: Callable[[random.Random], list[str]] = shuffled
) -> list[Run]:
    rng = random.Random(seed)
    return [Run(f"r{i}", "main", {"main": execute(order(rng), rule, rng)}) for i in range(n)]


def breaks(culprit: str, *victims: str) -> Rule:
    return lambda t, before, failed, rng: t in victims and culprit in before
