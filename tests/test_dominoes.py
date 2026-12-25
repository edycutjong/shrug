"""The pattern behind a suspect, and whether a run carries it."""

from made_up import breaks, f, pile
from shrug.engine.dominoes import fits, pattern
from shrug.engine.pile import Run


def chain(t, before, failed, rng):
    """b breaks d every time; d's failure breaks e and g; g's failure breaks h."""
    return (
        (t == f("d") and f("b") in before)
        or (t in (f("e"), f("g")) and f("d") in failed)
        or (t == f("h") and f("g") in failed)
    )


def test_the_chain_is_read_from_the_runs():
    p = pattern(pile(80, chain), [f("b")])
    assert p == {f("d"): ["always"], f("e"): [f("d")], f("g"): [f("d")], f("h"): [f("g")]}


def test_a_test_with_exceptions_is_unclear():
    def rule(t, before, failed, rng):
        return t == f("d") and f("b") in before and rng.random() < 0.5

    assert pattern(pile(40, rule), [f("b")]) == {f("d"): ["unclear"]}


def run(*rows):
    return Run("x", "main", {"main": tuple(rows)})


def test_does_this_run_carry_the_pattern():
    p = {f("d"): ["always"], f("e"): [f("d")]}
    b, d, e, other = (f("b"), False), (f("d"), True), (f("e"), True), (f("k"), True)
    assert fits(p, [f("b")], run(b, d), f("d"))
    assert not fits(p, [f("b")], run(d, b), f("d"))  # the suspect ran later
    assert fits(p, [f("b")], run(b, d, e), f("e"))
    assert not fits(p, [f("b")], run(b, (f("d"), False), e), f("e"))  # the domino did not fall
    assert not fits(p, [f("b")], run(d, b, e), f("e"))  # it fell before the suspect ran
    assert fits(p, [f("b")], run(b, d, other), f("k"))  # never seen failing: one domino is enough
    assert not fits(p, [f("b")], run(b, other), f("k"))
    assert fits({f("d"): ["always"]}, [f("b")], run(b, other), f("k"))  # no dominoes: the suspect is enough
    assert not fits(p, [f("b")], run(b, d), f("z"))  # the test did not run here


def test_a_process_without_the_suspect_says_nothing():
    alone = Run("y", "main", {"gw0": ((f("d"), True),), "gw1": ((f("b"), False), (f("d", 2), True))})
    assert pattern([alone], [f("b")]) == {f("d", 2): ["always"]}


def test_the_suspects_own_tests_are_not_dominoes():
    p = pattern(pile(30, breaks(f("b"), f("b", 2), f("d"))), [f("b"), f("b", 2)])
    assert set(p) == {f("d")}
