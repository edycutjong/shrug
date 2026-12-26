"""Experiments on real code: prove a suspect, repeat a proof, check an agent's own run."""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Collection, Sequence
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

from .case import Case, Condition
from .engine.dominoes import ALWAYS, UNCLEAR, pattern
from .engine.failure import Failure, read
from .engine.pile import Run, file_of, victims
from .engine.pool import name_of, twins
from .engine.prove import EACH, MOST_RUNS, Cells, paired, shorten
from .local import Kept
from .names import covered, plain
from .replay import SWITCHED_OFF, Arm, CantReplay, Checkout, Outcome, replay, target_commit, usable
from .scrub import scrub

Say = Callable[[str], None]
MINUTES = 30


class Lab:
    """Replays tests in one tree and counts every run."""

    def __init__(self, tree: Path, versions: dict[str, str]) -> None:
        self.tree, self.versions, self.runs = tree, versions, 0
        self.missing: set[str] = set()
        self.seen: dict[str, Failure] = {}

    def once(self, order: Sequence[str], arm: Arm, suspect: Collection[str] = ()) -> Outcome:
        self.runs += 1
        o = replay(self.tree, order, arm, self.versions)
        usable(o, suspect)
        self.missing |= set(o.missing)
        for t, f in o.broke.items():
            self.seen.setdefault(plain(t), f)
        return o

    def experiment(
        self, order: Sequence[str], condition: Condition, each: int, expected: Failure | None = None
    ) -> tuple[Cells, Failure | None]:
        def once(present: bool, i: int) -> Failure | None:
            return self.once(order, arm(condition, present, i), condition.names).failure

        return paired(once, each, expected)


def arm(c: Condition, present: bool, i: int) -> Arm:
    """How each condition is switched on and off (docs/method.md)."""
    if c.kind == "test":
        return Arm() if present else Arm(drop=c.names)
    if c.kind == "workers":
        # The replay plan is read in the main process and does not reach pytest-xdist's workers.
        raise CantReplay("this runner can't switch workers on and off yet")
    if c.kind == "hash_seed":
        return Arm(env={"PYTHONHASHSEED": c.value if present else str(1000 + i)})
    if c.kind == "tz":
        other = "+0700" if c.value == "+0000" else "UTC"
        return Arm(env={"TZ": posix_zone(c.value if present else other)})
    raise CantReplay(f"this runner can't switch {c.kind} on and off")


def posix_zone(offset: str) -> str:
    """The card holds the offset, "+0700". TZ wants POSIX, where the sign is the other way round."""
    if not re.fullmatch(r"[+-]\d{4}", offset):
        return offset
    sign = "-" if offset[0] == "+" else "+"
    return f"<{offset}>{sign}{offset[1:3]}:{offset[3:]}"


def conditions_of(name: str, cards: Sequence[Kept]) -> Condition | None:
    """Turns a nominated name into a condition that is on some card, or None: then nothing runs."""
    kind, sep, value = name.partition("=")
    if sep and kind in ("workers", "hash_seed", "tz"):
        on_card = any(k.card.conditions.get(kind) == value for k in cards)
        return Condition(kind, (), value) if on_card else None
    ran = {r.test for k in cards for w in k.card.workers for r in k.card.results(w)}
    if any(covered(t, [name]) for t in ran):
        return Condition("test", (name,))
    return None


def before(kept: Kept, target: str, names: Collection[str]) -> list[str] | None:
    """The recorded order up to the target, if the target failed there after one of `names`."""
    for w in kept.card.workers:
        rows = [r for r in kept.card.results(w) if r.outcome != "skipped"]
        order = [r.test for r in rows]
        if target not in order or not rows[order.index(target)].broke:
            continue
        order = order[: order.index(target) + 1]
        if not names or any(covered(t, names) for t in order[:-1]):
            return order
    return None


def pick(
    kept: Sequence[Kept], c: Condition, wanted: str | None, among: Collection[str] | None = None
) -> tuple[Kept, str, list[str]]:
    """The failing test and the run to replay: most often seen first, then the shortest order. `among` are
    the tests the pile can explain: one that fails in every run would prove nothing."""
    seen: dict[str, list[tuple[int, str, Kept, list[str]]]] = {}
    for k in kept:
        for r in k.card.failures():
            if wanted not in (None, r.test, plain(r.test)) or covered(r.test, c.names):
                continue
            if wanted is None and among is not None and r.test not in among:
                continue
            order = before(k, r.test, c.names)
            if order:
                seen.setdefault(r.test, []).append((len(order), k.id, k, order))
    if not seen:
        raise CantReplay("no recorded run has this test failing after the suspect")
    test = min(seen, key=lambda t: (-len(seen[t]), t))
    _, _, best, order = min(seen[test], key=lambda x: x[:2])
    return best, test, order


def prove(
    repo: Path,
    kept: Sequence[Kept],
    runs: Sequence[Run],
    condition: Condition,
    *,
    on: str | None = None,
    test: str | None = None,
    say: Say = lambda _: None,
    pool: dict[str, Any] | None = None,
    spent: int = 0,
) -> Case:
    """20 and 20 in the recorded order, then the list is shortened, then 20 and 20 with the short command."""
    source, target, order = pick(kept, condition, test, set(victims(runs)))
    commit, t0 = target_commit(repo, on), time.monotonic()
    record: dict[str, Any] = {"recorded_run": source.id, "order": len(order), "commit": commit}
    record["plugins"] = sorted(SWITCHED_OFF & source.card.versions.keys())
    with Checkout(repo, commit) as tree:
        lab = Lab(tree, source.card.versions)
        lab.runs = spent
        wide = wider(lab, order, condition, runs, target) if lab.runs + 2 * EACH + 7 <= MOST_RUNS else None
        if wide is not None:
            say(f"Dropping only {condition.text} changes nothing: it still fails 3 of 3 times.")
            say(f"It never ran without its neighbours, so the suspect is now {wide.text}.")
            record["widened_from"] = list(condition.names)
            condition = wide
        pattern_of = pattern(runs, suspects(runs, condition))
        c = Case(
            source.card.project, commit, condition, (target,), pattern=pattern_of, pool=pool or {}
        )  # fmt: skip
        if lab.runs + 2 * EACH > MOST_RUNS:
            return replace(c, state="suspect", experiment={**record, "why": "no runs left"})
        say(f"20 runs with {condition.text}, 20 without, in the recorded order of {len(order)} tests ...")
        cells, failure = lab.experiment(order, condition, EACH)
        record["recorded_order"] = asdict(cells)
        say(f"  {cells}")
        record |= {"cells": asdict(cells), "runs": lab.runs, "seconds": round(time.monotonic() - t0)}
        c = replace(c, looks_like=looks_like(lab, target))
        if cells.with_failed == 0:
            why = f"not reproduced on commit {commit[:7]}"
            say(f"  {why}")
            return replace(c, state="not proven", command=tuple(order), experiment={**record, "why": why})
        if not cells.proven or failure is None:
            return replace(c, state="not proven", command=tuple(order), experiment=record)
        short = plain_order(order)
        if condition.kind == "test":
            hint = short_hint(order, condition, pattern_of, target)
            say("shortening the list ...")
            known = failure
            found, cost = shorten(order, lambda o: known.same(lab.once(o, Arm()).failure), hint)
            record["shorten_runs"] = cost
            short = plain_order(found)
            condition = narrower(lab, order, condition, short)
            c = replace(c, pattern=pattern(runs, suspects(runs, condition)) or c.pattern)
        if lab.runs + 2 * EACH > MOST_RUNS or time.monotonic() - t0 > MINUTES * 60:
            return replace(
                c, state="suspect", command=tuple(short), experiment={**record, "why": "no runs left"}
            )
        say(f"20 and 20 again with the short command: {len(short)} names ...")
        cells, failure = lab.experiment(short, condition, EACH, failure)
        say(f"  {cells}")
        record |= {"cells": asdict(cells), "runs": lab.runs, "seconds": round(time.monotonic() - t0)}
        record["failure"] = [failure.type, failure.masked] if failure else []
        record["missing"] = sorted(lab.missing)
    state = "proven" if cells.proven else "not proven"
    return replace(c, state=state, condition=condition, command=tuple(short), experiment=record)


def wider(lab: Lab, order: Sequence[str], c: Condition, runs: Sequence[Run], target: str) -> Condition | None:
    """The tests that always ran together with the suspect, if they do the same damage without it.

    The pile can't tell such tests apart, and one odd run is enough to put the wrong one first.
    """
    together = twins(suspects(runs, c), runs) if c.kind == "test" else ()
    if set(together) <= set(suspects(runs, c)) or target in together:
        return None
    known = lab.once(order, Arm(), c.names).failure
    if known is None or not all(known.same(lab.once(order, Arm(drop=c.names)).failure) for _ in range(3)):
        return None
    if any(lab.once(order, Arm(drop=together)).failure for _ in range(3)):
        return None
    whole = name_of(together, runs)  # the file, or the names joined for reading: never match on the join
    return Condition("test", (whole,) if whole == file_of(together[0]) else together)


def narrower(lab: Lab, order: Sequence[str], c: Condition, short: Sequence[str]) -> Condition:
    """The short list may hold only a part of the suspect, say one of a file's two tests. Is that all of it?

    Yes only if the recorded order passes 3 of 3 times when just that part is dropped. Otherwise the rest of
    the suspect does the same damage, and the suspect stays as it was.
    """
    part = tuple(t for t in short[:-1] if covered(t, c.names))
    if not part or set(part) == set(c.names):
        return c
    if all(lab.once(order, Arm(drop=part)).failure is None for _ in range(3)):
        return Condition("test", part)
    return c


def plain_order(order: Sequence[str]) -> list[str]:
    """Whole test names, each once: a saved command holds no part in brackets, and is proven in that form."""
    return list(dict.fromkeys(plain(t) for t in order))


def suspects(runs: Sequence[Run], c: Condition) -> list[str]:
    return sorted({t for r in runs for t in r.ran if covered(t, c.names)})


def short_hint(
    order: Sequence[str], c: Condition, pattern_of: dict[str, list[str]], target: str
) -> list[str]:
    """The suspect, the dominoes that the pile names for this test, and nothing else."""
    need: list[str] = []
    todo = [target]
    while todo:
        for d in pattern_of.get(todo.pop(), []):
            if d not in (ALWAYS, UNCLEAR) and d not in need:
                need.append(d)
                todo.append(d)
    return [t for t in order[:-1] if covered(t, c.names) or t in need]


def looks_like(lab: Lab, target: str) -> tuple[tuple[str, str, str], ...]:
    """The error texts the replays showed, the target's first."""
    order = sorted(lab.seen, key=lambda t: (t != plain(target), t))
    return tuple((scrub(t), lab.seen[t].type, lab.seen[t].masked[:200]) for t in order)


def again(repo: Path, c: Case, versions: dict[str, str], on: str | None = None) -> tuple[Cells, str]:
    """The saved command, 20 with and 20 without, on a clean checkout. For approve and recheck."""
    commit = target_commit(repo, on)
    expected = Failure(*c.experiment["failure"]) if c.experiment.get("failure") else None
    versions = {**dict.fromkeys(c.experiment.get("plugins", []), ""), **versions}
    with Checkout(repo, commit) as tree:
        cells, _ = Lab(tree, versions).experiment(c.command, c.condition, EACH, expected)
    return cells, commit


def check(tree: Path, c: Case, kept: Kept, test: str) -> tuple[Cells, bool]:
    """The agent's own failed run of this test: 3 with the cause, 3 without. Second: was the cause in it?"""
    target = next((r.test for r in kept.card.failures() if test in (r.test, plain(r.test))), None)
    if target is None:
        raise CantReplay("no failed run of this test in this working folder")
    order = before(kept, target, ())
    if order is None:
        raise CantReplay("this test has no recorded order")
    if c.condition.kind == "test" and not any(covered(t, c.condition.names) for t in order[:-1]):
        return Cells(), False
    seen = read(kept.messages[target]) if target in kept.messages else None
    cells, _ = Lab(tree, kept.card.versions).experiment(order, c.condition, 3, seen)
    return cells, True
