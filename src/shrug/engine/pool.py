"""From runs to one suspect. The rules are fixed in docs/method.md; this file only carries them out."""

from __future__ import annotations

import itertools
import random
import struct
from collections import defaultdict
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass

from .pile import Run, file_of, prepare
from .stats import fisher

LINE = 0.05
DEALS = 999
FIXED_ORDER_FROM = 5
Counts = tuple[int, int, int, int]  # after and failed, after and passed, other and failed, other and passed


@dataclass(frozen=True)
class Suspect:
    """`tests`: all tests that can't be told apart. `name`: their file, if they are all it has here."""

    name: str
    tests: tuple[str, ...]
    counts: Counts
    score: float
    as_good: int  # of DEALS reshuffled piles, how many score as well or better
    second: bool = False

    @property
    def chance(self) -> float:
        return (self.as_good + 1) / (DEALS + 1)


@dataclass(frozen=True)
class Verdict:
    """`state`: suspect, late, not enough, or no failures. `fixed_order`: order could not be judged."""

    state: str
    runs: int
    failing_tests: tuple[str, ...]
    suspects: tuple[Suspect, ...] = ()
    second: tuple[Suspect, ...] = ()
    fixed_order: bool = False
    score: float | None = None
    as_good: int | None = None
    more_runs: int | None = None


class Table:
    """Counts for each condition, built once for each pair (run, results), so that dealing again is cheap."""

    def __init__(
        self,
        runs: Sequence[Run],
        victims: Collection[str],
        *,
        order: bool = True,
        no_candidates: Collection[str] = (),
        explained_by: Collection[str] = (),
    ) -> None:
        self.runs = runs
        tests = sorted({t for r in runs for t in r.ran} - set(no_candidates) - set(explained_by))
        pairs = sorted({c for r in runs for c in r.conditions.items()})
        self.names: list[str] = [f"after {t}" for t in tests] if order else []
        self.names += [f"late {k}0%" for k in range(1, 10)] if order else []
        self.names += [f"{k}={v}" for k, v in pairs]
        self.pairs, self.order, self.tests = pairs, order, tests
        # for each run and process: positions of the candidates, and (position, test) of the victims
        self.slots: list[list[tuple[list[float | None], list[tuple[int, str]]]]] = []
        for r in runs:
            slots = []
            for rows in r.workers.values():
                at = {t: i for i, (t, _) in enumerate(rows)}
                first = min((at[t] for t in explained_by if t in at), default=len(rows))
                vs = [(at[v], v) for v in victims if v in at and at[v] < first]
                places: list[float | None] = [at.get(t) for t in tests]
                # a test exactly on a mark is not after it; the small step keeps it from being left out
                places += [len(rows) * k / 10 - 0.5 + 1e-6 for k in range(1, 10)]
                slots.append((places, sorted(vs)))
            self.slots.append(slots)
        self.ran = [frozenset(v for _, vs in slots for _, v in vs) for slots in self.slots]
        self.broke = [frozenset(r.broke & ran) for r, ran in zip(runs, self.ran, strict=True)]
        self.packed: dict[tuple[int, frozenset[str]], int] = {}

    def _pack(self, i: int, broke: frozenset[str]) -> int:
        """One run's entries for all conditions as one long number, so that adding up a pile is one sum."""
        if (i, broke) in self.packed:
            return self.packed[i, broke]
        n = len(self.names)
        cells = bytearray(8 * n)
        if self.order:
            m = len(self.tests) + 9
            after, other = [0] * m, [0] * m  # 0 no entry, 1 passed, 2 failed
            for places, vs in self.slots[i]:
                if not vs:
                    continue
                bad = [p for p, v in vs if v in broke]
                lo, hi = (bad[0], bad[-1]) if bad else (len(places) + 10**9, -1)
                start, end = vs[0][0], vs[-1][0]
                for j, p in enumerate(places):
                    if p is None:
                        other[j] = max(other[j], 2 if bad else 1)
                        continue
                    if end > p:
                        after[j] = max(after[j], 2 if hi > p else 1)
                    if start < p:
                        other[j] = max(other[j], 2 if lo < p else 1)
            for j in range(m):
                if after[j]:
                    cells[8 * j + (0 if after[j] == 2 else 2)] = 1
                if other[j]:
                    cells[8 * j + (4 if other[j] == 2 else 6)] = 1
        if self.ran[i]:
            mine = self.runs[i].conditions
            for j, (k, v) in enumerate(self.pairs, n - len(self.pairs)):
                if k in mine:
                    cells[8 * j + (0 if mine[k] == v else 4) + (0 if broke else 2)] = 1
        self.packed[i, broke] = int.from_bytes(cells, "little")
        return self.packed[i, broke]

    def counts(self, broke: Sequence[frozenset[str]] | None = None) -> list[Counts]:
        total = sum(self._pack(i, b) for i, b in enumerate(self.broke if broke is None else broke))
        n = len(self.names)
        flat = struct.unpack(f"<{4 * n}H", total.to_bytes(8 * n, "little"))
        return [(flat[k], flat[k + 1], flat[k + 2], flat[k + 3]) for k in range(0, 4 * n, 4)]

    def as_dict(self) -> dict[str, Counts]:
        return {x: c for x, c in zip(self.names, self.counts(), strict=True) if any(c)}

    def best(self, factor: int, broke: Sequence[frozenset[str]] | None = None) -> tuple[float, Counts | None]:
        rows = [c for c in self.counts(broke) if any(c)]
        scores = [(fisher(*c) * len(rows) * factor, c) for c in rows if c[0]]
        return min(scores) if scores else (float("inf"), None)

    def as_good(self, factor: int, score: float, deals: int = DEALS, seed: int = 1) -> int:
        """Deals the results out again, only between runs of one branch in which the same victims ran."""
        groups: dict[tuple[str, frozenset[str]], list[int]] = defaultdict(list)
        for i, r in enumerate(self.runs):
            groups[r.branch, self.ran[i]].append(i)
        rng = random.Random(seed)
        dealt, hits = list(self.broke), 0
        for _ in range(deals):
            for members in groups.values():
                hand = [self.broke[i] for i in members]
                rng.shuffle(hand)
                for i, b in zip(members, hand, strict=True):
                    dealt[i] = b
            hits += self.best(factor, dealt)[0] <= score * (1 + 1e-9)
        return hits


def name_of(tests: Sequence[str], runs: Sequence[Run]) -> str:
    """The file, if these are all the tests it has in the pile."""
    file = file_of(tests[0])
    everything = {t for r in runs for t in r.ran if file_of(t) == file}
    return file if set(tests) == everything else ", ".join(tests)


def twins(names: Sequence[str], runs: Sequence[Run]) -> tuple[str, ...]:
    """These tests and those of the same files that ran in exactly the same runs. The pile can't tell
    them apart if one breaks something, whichever scores best."""
    ran = {t: frozenset(r.id for r in runs if t in r.ran) for t in {t for r in runs for t in r.ran}}
    files, seen = {file_of(t) for t in names}, {ran.get(t) for t in names}
    return tuple(sorted(t for t, where in ran.items() if file_of(t) in files and where in seen))


def look(
    table: Table, factor: int, second: bool, deals: int = DEALS
) -> tuple[str, tuple[Suspect, ...], float, int]:
    """One look at one table: the state, the suspects, the best score and the reshuffled piles as good."""
    score, counts = table.best(factor)
    if counts is None or score >= LINE:
        return "not enough", (), score, -1
    as_good = table.as_good(factor, score, deals)
    if (as_good + 1) / (deals + 1) > LINE:
        return "not enough", (), score, as_good
    tied = [x for x, c in table.as_dict().items() if c == counts]
    if any(x.startswith("late ") for x in tied):
        return "late", (), score, as_good
    tests = [x.removeprefix("after ") for x in tied if x.startswith("after ")]
    groups = [
        tuple(g) for _, g in itertools.groupby(sorted(tests, key=lambda t: (file_of(t), t)), key=file_of)
    ]
    found = [Suspect(name_of(g, table.runs), g, counts, score, as_good, second) for g in groups]
    found += [
        Suspect(x, (), counts, score, as_good, second) for x in tied if not x.startswith(("after ", "late "))
    ]
    return "suspect", tuple(found), score, as_good


def judge(runs: Iterable[Run], *, deals: int = DEALS, estimate: bool = False) -> Verdict:
    """The whole rule: branch rules, table, score, reshuffle check, second look."""
    pile, barred = prepare(runs)
    victims = sorted({t for r in pile for t in r.broke})
    if not victims:
        return Verdict("no failures", len(pile), ())
    orders = {tuple(tuple(t for t, _ in rows) for rows in r.workers.values()) for r in pile}
    fixed = len(orders) == 1 and len(pile) >= FIXED_ORDER_FROM
    table = Table(pile, victims, order=not fixed, no_candidates=barred)
    state, first, score, as_good = look(table, 1, False, deals)
    second: tuple[Suspect, ...] = ()
    if state == "suspect" and all(s.tests for s in first) and len({file_of(s.tests[0]) for s in first}) == 1:
        second = second_look(pile, first[0], barred, deals)
    return Verdict(
        state,
        len(pile),
        tuple(victims),
        first,
        second,
        fixed,
        None if score == float("inf") else score,
        None if as_good < 0 else as_good,
        more_runs(pile, barred) if estimate and state == "not enough" and not fixed else None,
    )


def second_look(
    pile: Sequence[Run], first: Suspect, barred: Collection[str], deals: int
) -> tuple[Suspect, ...]:
    """Only the pairs of run and failing test in which the first suspect had not run before that test."""
    left = set()
    for r in pile:
        for rows in r.workers.values():
            for t, bad in rows:
                if t in first.tests:
                    break
                if bad:
                    left.add(t)
    if not left:
        return ()
    table = Table(pile, left, no_candidates=barred, explained_by=first.tests)
    return look(table, 2, True, deals)[1]


def by_name(runs: Iterable[Run], *, deals: int = DEALS) -> Verdict:
    """The rival: the same rule for one failing test at a time, score times the number of failing tests."""
    pile, barred = prepare(runs)
    victims = sorted({t for r in pile for t in r.broke})
    answers = []
    for v in victims:
        state, found, score, as_good = look(
            Table(pile, [v], no_candidates=barred), len(victims), False, deals
        )
        answers.append((score, v, Verdict(state, len(pile), (v,), found, score=score, as_good=as_good)))
    if not answers:
        return Verdict("no failures", len(pile), ())
    return min(answers, key=lambda a: a[:2])[2]


def more_runs(pile: Sequence[Run], barred: Collection[str], draws: int = 60) -> int | None:
    """An estimate: how many more runs until piles drawn from this one name a suspect 8 times out of 10."""
    rng = random.Random(1)
    victims = sorted({t for r in pile for t in r.broke})
    for size in range(len(pile) + 2, 3 * len(pile) + 12, 2):
        named = 0
        for _ in range(draws):
            table = Table(
                [pile[i] for i in rng.choices(range(len(pile)), k=size)], victims, no_candidates=barred
            )
            named += table.best(1)[0] < LINE
        if named >= 0.8 * draws:
            return size - len(pile)
    return None
