"""Whole test names. `a.py::t` means that test and its `a.py::t[...]` cases, never `a.py::t_more`."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Sequence


def matches(name: str, test: str) -> bool:
    """Does this name (a file, a class, a function or one case) cover this test?"""
    return test == name or test.startswith((f"{name}::", f"{name}[") if "::" in name else (f"{name}::",))


def covered(test: str, names: Collection[str]) -> bool:
    return any(matches(n, test) for n in names)


def plain(test: str) -> str:
    """Without the part in brackets. That part can hold any text, so it never reaches another agent."""
    path, sep, name = test.partition("::")
    return path + sep + name.split("[", 1)[0]


def arrange(
    collected: Sequence[str], order: Iterable[str], drop: Collection[str], rest: bool = False
) -> tuple[list[str], list[str]]:
    """The collected tests in the wanted order, without the dropped ones. Second: wanted, but not there.
    With `rest`, tests that the list does not name follow at the end, in the order they were collected."""
    left = dict.fromkeys(collected)
    chosen, missing = [], []
    for name in order:
        found = [name] if name in left else [t for t in left if matches(name, t)]
        if not found and name not in collected and not any(matches(name, t) for t in collected):
            missing.append(name)
        for t in found:
            del left[t]
            if not covered(t, drop):
                chosen.append(t)
    if rest:
        chosen += [t for t in left if not covered(t, drop)]
    return chosen, missing
