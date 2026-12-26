"""The pile: every pooled run, reduced to what the table needs."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Collection, Iterable
from dataclasses import dataclass, field

from ..card import Card

FULL_PORT_RANGE = 5000  # fewer free ports than this counts as a narrow range


@dataclass(frozen=True)
class Run:
    """One run. `workers` holds, for each process, its tests in order: (id, broke). Skipped tests are gone.

    `whole` is True only if we know that the command did not pick a part of the suite.
    """

    id: str
    branch: str
    workers: dict[str, tuple[tuple[str, bool], ...]]
    conditions: dict[str, str] = field(default_factory=dict)
    whole: bool = False

    @property
    def ran(self) -> set[str]:
        return {t for rows in self.workers.values() for t, _ in rows}

    @property
    def broke(self) -> set[str]:
        return {t for rows in self.workers.values() for t, bad in rows if bad}

    def without(self, tests: Collection[str]) -> Run:
        kept = {w: tuple(r for r in rows if r[0] not in tests) for w, rows in self.workers.items()}
        return Run(self.id, self.branch, kept, self.conditions, self.whole)


def file_of(test: str) -> str:
    return test.split("::", 1)[0]


def grouped(name: str, value: str) -> str | None:
    """Run-wide values as the table sees them. None: the pile can't judge this one."""
    if name == "workers":
        return "one" if value in ("0", "1") else "more than one"
    if name == "clock":
        return "real" if value in ("", "none") else "shifted"
    if name == "ports":
        ends = [int(n) for n in re.findall(r"\d+", value)]
        return ("full" if ends[1] - ends[0] >= FULL_PORT_RANGE else "narrow") if len(ends) == 2 else None
    if name in ("load", "tz"):
        return value or None
    return None  # a random hash seed is new in every run


def run_of(run_id: str, card: Card) -> Run:
    rows = {
        w: tuple((r.test, r.broke) for r in card.results(w) if r.outcome != "skipped") for w in card.workers
    }
    found = {k: grouped(k, v) for k, v in card.conditions.items()}
    return Run(
        run_id,
        card.branch,
        rows,
        {k: v for k, v in found.items() if v},
        bool(card.whole) and card.exit_code in (0, 1),
    )


def prepare(runs: Iterable[Run]) -> tuple[list[Run], set[str]]:
    """Applies the branch rules. Returns the runs and the tests that may not be candidates."""
    pile = [r for r in runs if any(r.workers.values())]
    branches: dict[str, list[Run]] = defaultdict(list)
    for r in pile:
        branches[r.branch].append(r)
    if len(branches) < 2:
        return vary(pile), set()
    failed_on: dict[str, set[str]] = defaultdict(set)
    seen_on: dict[str, set[str]] = defaultdict(set)
    for name, part in branches.items():
        for r in part:
            for t in r.broke:
                failed_on[t].add(name)
            for t in r.ran:
                seen_on[file_of(t)].add(name)
    own = {
        t
        for t, where in failed_on.items()
        if len(where) == 1 and all(t in r.broke for r in branches[next(iter(where))] if t in r.ran)
    }
    # A file is known to be missing on a branch only if that branch has a run of the whole suite.
    whole = {name for name, part in branches.items() if any(r.whole for r in part)}
    alone = {f for f, where in seen_on.items() if len(where) == 1 and whole - where}
    kept = [r.without(own) for r in pile]
    return vary(kept), {t for r in kept for t in r.ran if file_of(t) in alone}


STUCK_FROM = 5  # a test seen fewer times than this may just have been unlucky every time


def victims(pile: Iterable[Run]) -> list[str]:
    """The failing tests a condition could explain. A test that failed in every run it ran in is left out: it
    fails with and without whatever varied, so nothing that varied can be why."""
    ran: Counter[str] = Counter()
    broke: Counter[str] = Counter()
    for r in pile:
        ran.update(r.ran)
        broke.update(r.broke)
    return sorted(t for t, n in broke.items() if n < ran[t] or ran[t] < STUCK_FROM)


def vary(runs: list[Run]) -> list[Run]:
    """Drops run-wide conditions that never varied: nothing can be learned from them."""
    values: dict[str, set[str]] = defaultdict(set)
    for r in runs:
        for k, v in r.conditions.items():
            values[k].add(v)
    return [
        Run(r.id, r.branch, r.workers, {k: v for k, v in r.conditions.items() if len(values[k]) > 1}, r.whole)
        for r in runs
    ]
