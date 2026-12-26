"""The four cells of "not my change", and what they are allowed to say. Arithmetic only.

|                      | cause present | cause absent |
|----------------------|---------------|--------------|
| with your change     | A             | B            |
| without your change  | C             | D            |

Each run of a cell is None (the test passed) or the whole error message it failed with.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from .failure import MASK
from .prove import EACH, NEEDED
from .stats import fisher

SUSPICIOUS = 0.05
EARLY = 5  # B fails in all of its first runs and D in none: yours at once

NOT_YOURS, YOURS, NOT_ENOUGH = "not yours", "yours", "not enough"

Runs = Sequence[str | None]


@dataclass(frozen=True)
class Verdict:
    word: str
    why: str


def failed(runs: Runs) -> int:
    return sum(r is not None for r in runs)


def worse(x: Runs, y: Runs) -> bool:
    """Does the test fail clearly more often in x than in y? One-sided Fisher, below 0.05."""
    if not x or not y:
        return False
    return fisher(failed(x), len(x) - failed(x), failed(y), len(y) - failed(y)) < SUSPICIOUS


def clearly_yours_early(b: Runs, d: Runs) -> bool:
    return len(b) == len(d) == EARLY and failed(b) == EARLY and failed(d) == 0


def split(message: str) -> tuple[str, tuple[str, ...]]:
    return MASK.sub("\0", message), tuple(MASK.findall(message))


def alike(c: Runs, a: Runs) -> tuple[int, int]:
    """How often C and A show C's own failure. The whole message is compared, and a number is left out only
    if it already differs among C's own runs."""
    seen = [split(m) for m in c if m is not None]
    if not seen:
        return 0, 0
    skeleton = Counter(s for s, _ in seen).most_common(1)[0][0]
    numbers = [n for s, n in seen if s == skeleton]
    steady = [i for i in range(len(numbers[0])) if len({n[i] for n in numbers}) == 1]

    def same(message: str | None) -> bool:
        if message is None:
            return False
        s, n = split(message)
        return s == skeleton and all(n[i] == numbers[0][i] for i in steady)

    return sum(map(same, c)), sum(map(same, a))


def judge(a: Runs, b: Runs, c: Runs, d: Runs, blocked: str = "") -> Verdict:
    """`blocked` says why "not yours" may not be said, however the cells look. "Yours" stands anyway."""
    without_cause = (
        f"With the cause out of the way it fails {failed(b)} of {len(b)} times with your change "
        f"and {failed(d)} of {len(d)} without it."
    )
    if worse(b, d):
        return Verdict(YOURS, without_cause)
    if worse(a, c):
        return Verdict(
            YOURS,
            f"With the known cause present it fails {failed(a)} of {len(a)} times with your change and "
            f"{failed(c)} of {len(c)} without it: it breaks only together with your change.",
        )
    if blocked:
        return Verdict(NOT_ENOUGH, blocked)
    if min(len(a), len(b), len(c), len(d)) < EACH:
        return Verdict(
            NOT_ENOUGH,
            "Not all runs were made (shrug excuse stops after 15 minutes), so nothing is ruled out.",
        )
    if failed(b) or failed(d):
        return Verdict(NOT_ENOUGH, without_cause + " The known cause is not the whole story.")
    in_c, in_a = alike(c, a)
    if in_c >= NEEDED and in_a >= NEEDED:
        return Verdict(
            NOT_YOURS,
            f"It fails the same way without your change ({in_c} of {len(c)}), and passes with your change "
            f"once the cause is out of the way (0 of {len(b)} failures).",
        )
    if failed(a) - in_a > len(a) - NEEDED:
        return Verdict(NOT_ENOUGH, "It fails differently with your change. Look at it.")
    return Verdict(
        NOT_ENOUGH,
        f"With the known cause it showed the same failure {in_a} of {len(a)} times with your change and "
        f"{in_c} of {len(c)} without it. {NEEDED} of {EACH} are needed on both.",
    )
