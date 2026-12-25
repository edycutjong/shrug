"""When are two failures the same failure? Same error type, same first line, numbers masked."""

from __future__ import annotations

import re
from dataclasses import dataclass

SPLIT = re.compile(r"^((?:[A-Za-z_]\w*\.)*[A-Z]\w*)(?::\s*|$)")
MASK = re.compile(r"0x[0-9a-fA-F]+|\d+(?:\.\d+)?")


@dataclass(frozen=True)
class Failure:
    """`type` is the error's own name, `line` the first line of its message."""

    type: str
    line: str

    @property
    def masked(self) -> str:
        return MASK.sub("#", self.line)

    def same(self, other: Failure | None) -> bool:
        return other is not None and self.type == other.type and self.masked == other.masked


def read(message: str) -> Failure:
    """From pytest's one-paragraph crash message, for example `ValueError: no such day`."""
    lines = message.strip().splitlines()
    first = lines[0].strip() if lines else ""
    if first == "assert" or first.startswith("assert "):  # pytest leaves the type out for a bare assert
        return Failure("AssertionError", first)
    found = SPLIT.match(first)
    if not found:
        return Failure("Error", first)
    return Failure(found[1].rsplit(".", 1)[-1], first[found.end() :])
