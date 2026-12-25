"""The case file: what is known about one cause, and where each number came from."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from typing import Any

from .engine.prove import Cells
from .names import plain

VERSION = "shrug-case/1"
STATES = ("suspect", "not proven", "proven", "approved", "retired")


@dataclass(frozen=True)
class Condition:
    """`kind`: test, workers, hash_seed or tz. For a test, `names` are the files or tests that are dropped."""

    kind: str
    names: tuple[str, ...] = ()
    value: str = ""

    @property
    def text(self) -> str:
        return ", ".join(self.names) if self.kind == "test" else f"{self.kind}={self.value}"


@dataclass(frozen=True)
class Case:
    project: str
    commit: str
    condition: Condition
    command: tuple[str, ...]  # tests in order, the failing one last. Never shell text
    state: str = "suspect"
    number: int = 0
    version: int = 1
    looks_like: tuple[tuple[str, str, str], ...] = ()  # failing test, error type, first line
    pattern: dict[str, list[str]] = field(default_factory=dict)
    because: str = ""
    pool: dict[str, Any] = field(default_factory=dict)
    experiment: dict[str, Any] = field(default_factory=dict)
    shrugs: tuple[dict[str, str], ...] = ()
    approved: dict[str, Any] = field(default_factory=dict)

    @property
    def key(self) -> str:
        """The same cause gives the same key: no counts, no run ids, no commit."""
        what = [self.project, self.condition.kind, *self.condition.names, self.condition.value, *self.command]
        return hashlib.sha256(json.dumps(what).encode()).hexdigest()[:16]

    @property
    def target(self) -> str:
        return self.command[-1]

    @property
    def tests(self) -> set[str]:
        """Every test this cause explains, without the brackets of a parameter."""
        return {plain(t) for t in (*self.pattern, self.target)}

    @property
    def dominoes(self) -> list[str]:
        """The tests between suspect and failing test that have to fail first, most frequent first."""
        found = [d for ds in self.pattern.values() for d in ds if d not in ("always", "unclear")]
        return sorted(set(found), key=lambda d: (-found.count(d), d))

    @property
    def title(self) -> str:
        """One sentence, made by code from the condition and the pattern."""
        if self.condition.kind != "test":
            return f"Fails under {self.condition.text}."
        victims = {plain(t) for t in self.pattern}
        head = f"{self.condition.text} breaks tests that run after it"
        if not self.dominoes:
            return f"{head}: {len(victims)} seen so far."
        first = plain(self.dominoes[0])
        through = {plain(t) for t, ds in self.pattern.items() if self.dominoes[0] in ds}
        return f"{head}. It breaks {first}, and that failure takes {len(through)} more tests with it."

    def dumps(self) -> str:
        d = {"format": VERSION, **asdict(self), "key": self.key, "title": self.title}
        return json.dumps(d, indent=1, sort_keys=True, ensure_ascii=False)

    @property
    def cells(self) -> Cells:
        return Cells(**self.experiment["cells"]) if self.experiment.get("cells") else Cells()


def loads(text: str) -> Case:
    d = json.loads(text)
    if d.pop("format", None) != VERSION:
        raise ValueError("not a case file of a known version")
    d.pop("key"), d.pop("title")
    d["condition"] = Condition(
        d["condition"]["kind"], tuple(d["condition"]["names"]), d["condition"]["value"]
    )
    d["command"] = tuple(d["command"])
    d["looks_like"] = tuple((a, b, c) for a, b, c in d["looks_like"])
    d["shrugs"] = tuple(d["shrugs"])
    return Case(**d)
