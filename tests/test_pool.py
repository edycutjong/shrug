"""The engine against piles whose cause we made up ourselves (docs/method.md, "The pool")."""

import math
import random
from pathlib import Path

import pytest

from made_up import FILES, SUITE, breaks, execute, f, pile, shuffled
from shrug.card import Block, Card, Result, group
from shrug.engine import pool
from shrug.engine.pile import Run, grouped, prepare, run_of, victims
from shrug.engine.pool import Table, by_name, judge, twins
from shrug.engine.stats import fisher

VICTIMS = [f("d"), f("e", 2), f("f", 3), f("g"), f("h", 2)]


def names(verdict):
    return [s.name for s in verdict.suspects]


def test_fisher_against_known_values():
    assert fisher(3, 0, 0, 3) == pytest.approx(1 / 20)
    assert fisher(1, 9, 11, 3) == pytest.approx(0.99996634, abs=1e-7)
    assert fisher(0, 5, 5, 0) == 1.0


def test_fisher_is_right_for_every_table_of_up_to_40_runs():
    """All 135,750 ways to split 1 to 40 runs into failed and passed with and without X, in whole numbers."""
    tables = 0
    for n in range(1, 41):
        for row in range(n + 1):
            for col in range(n + 1):
                ways, tail = math.comb(n, col), 0
                for a in range(min(row, col), max(0, row + col - n) - 1, -1):
                    tail += math.comb(row, a) * math.comb(n - row, col - a)
                    assert fisher(a, row - a, col - a, n - row - col + a) == pytest.approx(
                        tail / ways, rel=1e-9
                    )
                    tables += 1
    assert tables == 135_750


def test_one_culprit_many_victims():
    v = judge(pile(40, breaks(f("b", 2), *VICTIMS)))
    assert v.state == "suspect"
    assert all(t.startswith("tests/test_b.py") for s in v.suspects for t in s.tests)
    assert set(v.failing_tests) == set(VICTIMS)
    assert v.suspects[0].score < 0.05 and v.suspects[0].chance <= 0.05


def test_tests_that_always_come_together_are_one_suspect():
    """Shuffled by file, the three tests of a file always run side by side. The experiment separates them."""
    (s,) = judge(pile(40, breaks(f("b", 1), *VICTIMS))).suspects
    assert s.name == "tests/test_b.py"
    assert s.tests == (f("b", 1), f("b", 2), f("b", 3))


def test_the_same_answer_every_time():
    runs = pile(30, breaks(f("b"), *VICTIMS), seed=4)
    assert judge(runs) == judge(runs)


def test_two_culprits_are_found_one_after_the_other():
    def rule(t, before, failed, rng):
        return (t in (f("d"), f("e")) and f("b") in before) or (t in (f("h"), f("i")) and f("c") in before)

    v = judge(pile(80, rule, seed=2))
    found = {s.name for s in v.suspects} | {s.name for s in v.second}
    assert found == {"tests/test_b.py", "tests/test_c.py"}
    assert all(s.second for s in v.second)


def test_no_culprit_gives_no_name():
    """Each test fails now and then for itself. At most a few piles in a hundred may name somebody."""
    named = sum(
        judge(pile(20, lambda t, b, x, rng: t in VICTIMS and rng.random() < 0.15, seed=s), deals=199).state
        == "suspect"
        for s in range(40)
    )
    assert named <= 2


def test_too_few_runs_say_so_and_estimate_how_many_more():
    v = judge(pile(8, breaks(f("b"), *VICTIMS), seed=3), estimate=True)
    assert v.state == "not enough" and not v.suspects
    assert v.more_runs and v.more_runs > 0


def test_nothing_failed():
    assert judge(pile(5, lambda *_: False)).state == "no failures"
    assert by_name(pile(5, lambda *_: False)).state == "no failures"
    assert judge([]).state == "no failures"


def test_no_estimate_when_no_number_of_runs_would_help():
    runs = pile(6, lambda t, b, x, rng: t == f("a") and rng.random() < 0.3, seed=1)
    assert judge(runs, estimate=True).more_runs is None


def test_a_guilty_test_that_fails_itself_is_still_found():
    def rule(t, before, failed, rng):
        return t == f("b") or (t in VICTIMS and f("b") in before)

    v = judge(pile(60, rule, seed=5))
    # It fails every time, so its failures are left out as something to explain. That leaves its file as
    # the suspect; the experiment then drops one test at a time and finds which.
    assert names(v) == ["tests/test_b.py"]


def test_innocent_files_at_60_runs_are_explained_away():
    """With many runs, files that merely tend to sit early look guilty too. Only one suspect may remain."""
    for seed in range(5):
        v = judge(pile(60, breaks(f("b"), *VICTIMS), seed=seed), deals=199)
        assert names(v) == ["tests/test_b.py"] and not v.second


def late(t, before, failed, rng):
    return t in VICTIMS and len(before) >= 24


def test_failing_late_names_no_test():
    states = [judge(pile(30, late, seed=s), deals=199) for s in range(20)]
    assert sum(v.state == "late" for v in states) >= 15
    assert all(not v.suspects for v in states if v.state == "late")
    assert sum(v.state == "suspect" for v in states) <= 2


def test_a_failure_exactly_on_a_late_mark_is_not_after_it():
    """Three tests: the middle one stands exactly on the mark. The SQL twin found this."""
    middle = Run("r", "main", {"main": (("a.py::t", False), ("b.py::t", True), ("c.py::t", False))})
    assert Table([middle], ["b.py::t"]).as_dict()["late 50%"] == (0, 0, 1, 0)


def test_two_unrelated_flaky_tests_in_a_fixed_order():
    def rule(t, before, failed, rng):
        return rng.random() < {f("a"): 0.1, f("l", 3): 0.5}.get(t, 0)

    v = judge(pile(40, rule, order=lambda rng: list(SUITE)))
    assert v.fixed_order and v.state != "suspect"
    assert Table(pile(40, rule, order=lambda rng: list(SUITE)), [f("a")], order=False).as_dict() == {}


def test_order_is_still_open_with_four_equal_runs():
    assert not judge(pile(4, breaks(f("b"), f("d")), order=lambda rng: list(SUITE))).fixed_order


def test_a_run_wide_condition_is_judged_in_a_fixed_order():
    """It only fails with two workers. Order says nothing here, the worker count does."""
    runs = []
    for i in range(24):
        two = i % 2 == 1
        parts = {"gw0": SUITE[:18], "gw1": SUITE[18:]} if two else {"main": SUITE}
        rows = {w: tuple((t, two and t == f("j")) for t in ts) for w, ts in parts.items()}
        runs.append(Run(f"r{i}", "main", rows, {"workers": "more than one" if two else "one", "tz": "+0700"}))
    v = judge(runs)
    assert names(v) == ["workers=more than one"]
    assert v.suspects[0].tests == ()
    unknown = Run("old", "main", {"main": ((f("j"), False),)}, {"tz": "UTC"})  # a card without a worker count
    assert Table([*runs, unknown], [f("j")]).as_dict()["workers=one"] == (0, 12, 12, 0)


def test_order_counts_only_inside_one_process():
    """The culprit and its victims in different processes: nothing fails, and nobody else gets the blame."""
    rng = random.Random(7)
    runs = []
    for i in range(50):
        files = shuffled(rng)
        half = rng.randrange(6, 30, 3)
        parts = {"gw0": files[:half], "gw1": files[half:]}
        rule = breaks(f("b"), *VICTIMS)
        runs.append(Run(f"r{i}", "main", {w: execute(ts, rule, rng) for w, ts in parts.items()}))
    assert names(judge(runs)) == ["tests/test_b.py"]


def test_partial_runs_without_a_shuffler():
    """Fixed order, agents run only parts of the suite: runs without the culprit are the comparison."""

    def part(rng):
        picked = FILES if rng.random() < 0.4 else rng.sample(FILES, rng.randint(3, 8))
        return [t for t in SUITE if t.split("::")[0] in picked]

    right = wrong = 0
    for seed in range(10):
        v = judge(pile(60, breaks(f("b"), f("j"), f("k"), f("l")), seed=seed, order=part), deals=199)
        right += names(v) == ["tests/test_b.py"]
        wrong += v.state == "suspect" and names(v) != ["tests/test_b.py"]
    assert right >= 7 and wrong == 0


def on(branch, runs):
    return [Run(f"{branch}-{r.id}", branch, r.workers, r.conditions, True) for r in runs]


def test_two_branches_in_a_fixed_order_blame_nobody():
    """The branch's own new test fails there every time. That is the branch's problem, not an order cause."""
    new = "tests/test_new.py::test_it"
    main = on("main", pile(20, lambda *_: False, order=lambda rng: list(SUITE)))
    work = on("work", pile(20, lambda t, *_: t == new, order=lambda rng: [*SUITE, new]))
    assert judge(main + work).state == "no failures"
    flaky = on(
        "work", pile(20, lambda t, b, x, rng: t == new and rng.random() < 0.9, order=lambda r: [*SUITE, new])
    )
    assert judge(main + flaky).state != "suspect"


def test_a_file_that_exists_on_one_branch_only_is_no_candidate():
    new = "tests/test_new.py::test_it"
    main = on("main", pile(5, lambda t, b, x, r: t == f("d") and r.random() < 0.5))
    work = on(
        "work", pile(5, lambda t, b, x, r: t == f("d") and r.random() < 0.5, order=lambda r: [new, *SUITE])
    )
    assert prepare(main + work)[1] == {new}
    partial = [Run(r.id, r.branch, r.workers) for r in main]  # not known to be whole: may have left it out
    assert prepare(partial + work)[1] == set()


def test_sorted_by_name_needs_more_runs():
    """Three rare victims of one culprit: the pile as a whole speaks before any single name does."""

    def rule(t, before, failed, rng):
        return t in VICTIMS and f("b") in before and rng.random() < 0.45

    by_cause = sum(names(judge(pile(26, rule, seed=s), deals=199)) == ["tests/test_b.py"] for s in range(12))
    by_test = sum(by_name(pile(26, rule, seed=s), deals=199).state == "suspect" for s in range(12))
    assert by_cause > by_test


def card(rows, **more):
    base = dict(
        project="p", commit="c", tree="t", branch="main", tool="x", agent="a", started="", seconds=1.0
    )
    return Card(**base, uid="u", exit_code=1, workers={"main": group(rows)}, **more)


def test_a_card_becomes_a_run():
    rows = [Result("a.py::t", "passed"), Result("a.py::s", "skipped"), Result("b.py::t", "error")]
    r = run_of(
        "id", card(rows, conditions={"workers": "4", "hash_seed": "random", "tz": "+0700"}, whole=True)
    )
    assert r.workers == {"main": (("a.py::t", False), ("b.py::t", True))}
    assert r.conditions == {"workers": "more than one", "tz": "+0700"} and r.whole
    assert r.broke == {"b.py::t"}
    assert Block("a.py", ("t",), ".") == card(rows[:1]).workers["main"][0]


@pytest.mark.parametrize(
    ("name", "value", "group_"),
    [
        ("workers", "1", "one"),
        ("clock", "none", "real"),
        ("clock", "+40y", "shifted"),
        ("ports", "32768-60999", "full"),
        ("ports", "40000-40010", "narrow"),
        ("ports", "?", None),
        ("load", "high", "high"),
        ("hash_seed", "17", None),
    ],
)
def test_run_wide_values_are_grouped(name, value, group_):
    assert grouped(name, value) == group_


def test_the_score_alone_is_not_enough(monkeypatch):
    """A low score that many reshuffled piles reach as well names nobody."""
    runs = pile(40, breaks(f("b"), *VICTIMS))
    monkeypatch.setattr(pool.Table, "as_good", lambda *a: 500)
    v = judge(runs)
    assert v.state == "not enough" and v.as_good == 500


def test_a_tie_between_files_shows_both():
    """Two files that always run side by side, in this order, can't be told apart by any number of runs."""
    pair = [f("b"), f("c")]

    def order(rng):
        rest = [t for t in shuffled(rng) if t[11] not in "bc"]
        i = rng.randrange(0, len(rest) + 1, 3)
        return rest[:i] + pair + rest[i:]

    v = judge(pile(40, breaks(f("b"), *VICTIMS), order=order))
    assert names(v) == ["tests/test_b.py", "tests/test_c.py"] and not v.second


def test_the_engine_knows_no_words():
    """Nothing an agent says can reach the engine: a run has no field for it."""
    assert set(Run.__dataclass_fields__) == {"id", "branch", "workers", "conditions", "whole"}
    for path in Path(pool.__file__).parent.glob("*.py"):
        text = path.read_text("utf-8")
        assert "import requests" not in text and "urllib" not in text and "import time" not in text


def test_tests_that_always_ran_together_are_twins():
    runs = pile(20, breaks(f("a"), f("e")))
    whole_file = (f("a", 1), f("a", 2), f("a", 3))
    assert twins((f("a"),), runs) == whole_file
    alone = Run("alone", "main", {"main": ((f("a"), False),)})
    assert twins((f("a"),), [*runs, alone]) == (f("a"),), "one run of its own is enough to tell them apart"


def test_a_test_that_always_fails_explains_nothing_and_blames_nobody():
    """Seen on `odinweb`: tests that fail in every run made the pool name an innocent test."""
    runs = [
        Run(str(i), "main", {"main": (("a.py::x", False), ("b.py::stuck", True), ("c.py::y", i % 2 == 0))})
        for i in range(12)
    ]
    assert victims(runs) == ["c.py::y"]
    assert victims(runs[:4]) == ["b.py::stuck", "c.py::y"], "4 runs may be bad luck"
    only = [Run(str(i), "main", {"main": (("a.py::x", False), ("b.py::stuck", True))}) for i in range(8)]
    assert judge(only).state == "not enough" and not judge(only).suspects
