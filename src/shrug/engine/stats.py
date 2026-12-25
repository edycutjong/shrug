"""One-sided Fisher exact test."""

from __future__ import annotations

import functools
import math


@functools.cache
def fisher(a: int, b: int, c: int, d: int) -> float:
    """Chance of `a` or more failures in the first row (a failed, b passed) against the second (c, d)."""
    n, row, col = a + b + c + d, a + b, a + c
    log = math.lgamma
    fixed = log(row + 1) + log(n - row + 1) + log(col + 1) + log(n - col + 1) - log(n + 1)
    return min(
        1.0,
        sum(
            math.exp(fixed - log(x + 1) - log(row - x + 1) - log(col - x + 1) - log(n - row - col + x + 1))
            for x in range(a, min(row, col) + 1)
            if n - row - col + x >= 0
        ),
    )
