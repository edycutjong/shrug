"""The pattern behind a suspect: which other failure stands between it and the failing test?

A pattern for the case text and for the card filter. Never a proof.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable

from .pile import Run

ALWAYS = "always"
UNCLEAR = "unclear"


def after(runs: Iterable[Run], suspect: Collection[str]) -> list[dict[str, tuple[int, bool]]]:
    """For each process that ran the suspect: what ran after its first test. Test -> (place, broke)."""
    found = []
    for r in runs:
        for rows in r.workers.values():
            start = next((i for i, (t, _) in enumerate(rows) if t in suspect), None)
            if start is not None:
                found.append(
                    {t: (i, bad) for i, (t, bad) in enumerate(rows) if i > start and t not in suspect}
                )
    return found


def pattern(runs: Iterable[Run], suspect: Collection[str]) -> dict[str, list[str]]:
    """For each failing test: ["always"], the names of its dominoes, or ["unclear"]."""
    parts = after(runs, suspect)
    failing = sorted({t for p in parts for t, (_, bad) in p.items() if bad})
    answer = {}
    for v in failing:
        cases = [(p, *p[v]) for p in parts if v in p]
        if all(bad for *_, bad in cases):
            answer[v] = [ALWAYS]
            continue
        fits = [
            d
            for d in failing
            if d != v and all((d in p and p[d][1] and p[d][0] < place) == bad for p, place, bad in cases)
        ]
        answer[v] = fits or [UNCLEAR]
    return answer


def fits(pattern_of: dict[str, list[str]], suspect: Collection[str], run: Run, test: str) -> bool:
    """Is the whole pattern for this test on this run's card? (docs/method.md, spec: the card filter)"""
    for rows in run.workers.values():
        names = [t for t, _ in rows]
        if test not in names:
            continue
        end = names.index(test)
        start = next((i for i, t in enumerate(names[:end]) if t in suspect), None)
        if start is None:
            return False
        between = {t for t, bad in rows[start + 1 : end] if bad}
        need = pattern_of.get(test, [UNCLEAR])
        if need == [ALWAYS]:
            return True
        if need != [UNCLEAR]:
            return set(need) <= between
        dominoes = {d for ds in pattern_of.values() for d in ds if d not in (ALWAYS, UNCLEAR)}
        return bool(dominoes & between) if dominoes else True
    return False
