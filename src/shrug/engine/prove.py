"""The paired experiment: 20 with the suspect, 20 without. It decides; words and guesses don't."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace

from .failure import Failure

EACH = 20
NEEDED, ALLOWED = 19, 1
MOST_RUNS = 150
SHORTEN_RUNS = 30


@dataclass(frozen=True)
class Cells:
    """How often the same failure came, with and without. `other` counts different failures in both arms,
    `without_other` those without the suspect."""

    with_failed: int = 0
    with_runs: int = 0
    without_failed: int = 0
    without_runs: int = 0
    other: int = 0
    without_other: int = 0

    def holds(self, each: int, needed: int, allowed: int) -> bool:
        return (
            self.with_runs == self.without_runs == each
            and self.with_failed >= needed
            and self.without_failed + self.without_other <= allowed
        )

    def __str__(self) -> str:
        return (
            f"fails {self.with_failed} of {self.with_runs} times with it, "
            f"{self.without_failed} of {self.without_runs} without"
            + (f" ({self.without_other} more with another error)" if self.without_other else "")
        )

    @property
    def proven(self) -> bool:
        return self.holds(EACH, NEEDED, ALLOWED)

    @property
    def confirmed(self) -> bool:
        """`shrug check`: 3 of 3 with, 0 of 3 without."""
        return self.holds(3, 3, 0)


Once = Callable[[bool, int], Failure | None]  # (with the suspect?, which round) -> the failure, if any


def paired(once: Once, each: int, expected: Failure | None = None) -> tuple[Cells, Failure | None]:
    """Alternates with and without. `expected` defaults to the first failure seen with it."""
    c = Cells()
    for i in range(each):
        for present in (True, False):
            got = once(present, i)
            if expected is None and present:
                expected = got
            same = got is not None and got.same(expected)
            if got is not None and not same:
                c = replace(c, other=c.other + 1, without_other=c.without_other + (not present))
            if present:
                c = replace(c, with_runs=c.with_runs + 1, with_failed=c.with_failed + same)
            else:
                c = replace(c, without_runs=c.without_runs + 1, without_failed=c.without_failed + same)
    return c, expected


def shorten(
    order: Sequence[str], fails: Callable[[Sequence[str]], bool], hint: Sequence[str] = (), budget: int = 0
) -> tuple[list[str], int]:
    """Delta debugging on everything before the target (the last name). Returns the list and the runs it cost.

    `fails` replays a list once. A piece is dropped only if the rest still fails 3 of 3, so tests that are
    needed together stay together. `hint` is a short list worth trying first.
    """
    budget = budget or SHORTEN_RUNS
    *before, target = order
    spent = 0

    def still(rest: Sequence[str]) -> bool:
        nonlocal spent
        for _ in range(3):
            if spent >= budget:
                return False
            spent += 1
            if not fails([*rest, target]):
                return False
        return True

    if hint and len(hint) < len(before) and still(hint):
        before = list(hint)
    parts = 2
    while before and spent < budget:
        size = -(-len(before) // parts)
        chunks = [before[i : i + size] for i in range(0, len(before), size)]
        for i in range(len(chunks)):
            rest = [t for j, chunk in enumerate(chunks) if j != i for t in chunk]
            if still(rest):
                before, parts = rest, max(parts - 1, 2)
                break
        else:
            if size == 1:
                break
            parts = min(parts * 2, len(before))
    return [*before, target], spent
