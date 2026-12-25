"""The run card: which tests ran in which order, what they did, and the conditions of the run.

A fixed list of fields and no file contents. `shrug run` scrubs names before they get here.
"""

from __future__ import annotations

import hashlib
import itertools
import json
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, field
from typing import Any

MARK = "shrug-card/1"
LETTER = {"passed": ".", "failed": "F", "error": "E", "skipped": "s"}
OUTCOME = {v: k for k, v in LETTER.items()}


@dataclass(frozen=True)
class Result:
    """One test in one run: its id and the worst of setup, call and teardown."""

    test: str
    outcome: str

    @property
    def file(self) -> str:
        return self.test.split("::", 1)[0]

    @property
    def broke(self) -> bool:
        return self.outcome in ("failed", "error")


@dataclass(frozen=True)
class Block:
    """Tests of one file that ran one after the other, one outcome letter each."""

    file: str
    tests: tuple[str, ...]
    outcomes: str


@dataclass(frozen=True)
class Card:
    """`exit_code` is pytest's own: 2 or more means tests are missing here. `uid` keeps equal runs apart."""

    project: str
    commit: str
    tree: str
    branch: str
    tool: str
    agent: str
    started: str
    seconds: float
    uid: str
    exit_code: int
    workers: dict[str, tuple[Block, ...]]
    order_seed: str | None = None
    conditions: dict[str, str] = field(default_factory=dict)
    versions: dict[str, str] = field(default_factory=dict)
    whole: bool | None = None  # did the command run the whole suite? None: not known

    def results(self, worker: str = "main") -> list[Result]:
        return ungroup(self.workers.get(worker, ()))

    def failures(self) -> list[Result]:
        return [r for w in self.workers for r in self.results(w) if r.broke]


class BadCard(ValueError):
    """The text is not a whole, unchanged card."""


def group(results: Iterable[Result]) -> tuple[Block, ...]:
    blocks = []
    for file, part in itertools.groupby(results, key=lambda r: r.file):
        tests = list(part)
        names = tuple(r.test.split("::", 1)[1] if "::" in r.test else "" for r in tests)
        blocks.append(Block(file, names, "".join(LETTER[r.outcome] for r in tests)))
    return tuple(blocks)


def ungroup(blocks: Sequence[Block]) -> list[Result]:
    return [
        Result(f"{b.file}::{name}" if name else b.file, OUTCOME[letter])
        for b in blocks
        for name, letter in zip(b.tests, b.outcomes, strict=True)
    ]


def dumps(card: Card) -> str:
    """One canonical line: the same card always gives the same text, so its hash can be its id."""
    d = asdict(card)
    d["workers"] = {
        w: [[b.file, list(b.tests), b.outcomes] for b in blocks] for w, blocks in card.workers.items()
    }
    return json.dumps(d, sort_keys=True, separators=(",", ":"))


def run_id(card: Card) -> str:
    return hashlib.sha256(dumps(card).encode()).hexdigest()


def seal(card: Card) -> str:
    """The card as it travels: the mark and its hash, then the card."""
    return f"{MARK} {run_id(card)}\n{dumps(card)}"


def unseal(text: str) -> Card:
    """Find a sealed card in a text. Raises BadCard if it was cut, changed or has an unknown version."""
    _, _, rest = text.partition(MARK + " ")
    if not rest:
        raise BadCard("no card of a known version")
    digest, _, body = rest.partition("\n")
    line = body.split("\n", 1)[0]
    if hashlib.sha256(line.encode()).hexdigest() != digest.strip():
        raise BadCard("the hash does not match: the card was cut or changed")
    return loads(line)


def loads(line: str) -> Card:
    d: dict[str, Any] = json.loads(line)
    d["workers"] = {
        w: tuple(Block(f, tuple(names), letters) for f, names, letters in blocks)
        for w, blocks in d["workers"].items()
    }
    return Card(**d)
