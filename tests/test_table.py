"""The run table on a real database: SQL and engine count the same, and a dropped table comes back whole.

Needs a Postgres or YugabyteDB: SHRUG_TEST_DB=postgresql://... Without one these tests are skipped.
"""

import json
import os
import random
from dataclasses import replace
from pathlib import Path

import pytest

from shrug.card import Card, Result, group, seal, unseal
from shrug.engine.dominoes import pattern
from shrug.engine.pile import Run
from shrug.engine.pool import judge
from shrug.memory import Harvest
from shrug.table import check, compare, counts, dominoes, read, rebuild

URL = os.environ.get("SHRUG_TEST_DB", "")
pytestmark = pytest.mark.skipif(not URL, reason="no database: set SHRUG_TEST_DB")
RECORDED = Path(__file__).parents[1] / "data/runs/freezegun-script.jsonl"


def cards(split: bool = False) -> list[Card]:
    """The 60 recorded freezegun runs. With `split` their files go to two made-up workers in turn."""
    found = []
    for n, line in enumerate(RECORDED.read_text("utf-8").splitlines()):
        d = json.loads(line)
        rows = [Result(t, o) for t, o in d["results"]]
        files = list(dict.fromkeys(r.file for r in rows))
        parts = {"main": rows}
        if split:
            parts = {
                w: [r for r in rows if files.index(r.file) % 2 == i] for i, w in enumerate(("gw0", "gw1"))
            }
        found.append(
            Card(
                project="freezegun", commit=d["commit"], tree="t", branch="main",
                tool="script", agent="script.1",
                started=f"2026-12-25T00:{n:02d}:00+00:00", seconds=1.0, uid=str(n), exit_code=1,
                workers={w: group(r) for w, r in parts.items()},
                conditions={"tz": "+0000" if n % 3 else "+0700", "load": "high" if n % 5 else "low"},
            )
        )  # fmt: skip
    return found


def held(some: list[Card]) -> Harvest:
    h = Harvest()
    for n, c in enumerate(some):
        h.add(f"c{n % 4}", f"m{n}", "shrug run -- pytest", f"x\n{seal(c)}")
    return h


@pytest.mark.parametrize("split", [False, True])
def test_sql_and_engine_agree_on_every_condition(split):
    runs = held(cards(split)).runs()
    assert len(runs) == 60
    assert compare(URL, runs) == []
    assert len(counts(URL, runs)) > 100


def test_they_agree_on_the_runs_of_the_agents():
    """Runs of single files and of whole suites, twelve branches. This pile once showed a difference."""
    kept = Path(__file__).parents[1] / "evidence" / "p1b" / "pile.jsonl"
    some = [unseal(json.loads(x)["card"]) for x in kept.read_text("utf-8").splitlines()]
    assert compare(URL, held(some).runs()) == []


def test_they_agree_on_two_branches_with_partial_runs():
    rng = random.Random(3)
    some = []
    for n, c in enumerate(cards()):
        rows = c.results()
        rows = rows if n % 2 else rows[: rng.randint(10, len(rows))]
        some.append(replace(c, branch="work" if n % 3 else "main", workers={"main": group(rows)}))
    assert compare(URL, held(some).runs()) == []


def test_drop_the_table_and_get_the_same_suspects():
    h = held(cards())
    first = rebuild(URL, h)
    before = judge(read(URL, "freezegun"), deals=199)
    assert [s.name for s in before.suspects] == ["tests/test_utils.py"]
    assert rebuild(URL, h) == first, "the second rebuild starts from nothing and ends the same"
    assert judge(read(URL, "freezegun"), deals=199) == before == judge(h.runs(), deals=199)
    assert read(URL, "another") == []


def test_the_words_come_along():
    h = held(cards()[:3])
    failed = next(i for i, c in h.cards.items() if c.failures())
    h.add("c0", "m9", f"shrug-words/1 {failed}", "said\nUnrelated.")
    assert rebuild(URL, h).endswith("1 shrugs")
    assert isinstance(read(URL)[0], Run)


def test_sql_and_engine_see_the_same_dominoes():
    runs = held(cards()).runs()
    suspect = {t for r in runs for t in r.ran if t.startswith("tests/test_utils.py")}
    found = dominoes(URL, runs, suspect)
    assert found == pattern(runs, suspect) and any(found.values())


def test_the_table_alone_gives_the_same_answer_on_two_branches():
    """The branch rules need to know which runs were whole suites. The table keeps that too."""
    some = [replace(c, branch="work" if n % 3 else "main", whole=n % 2 == 0) for n, c in enumerate(cards())]
    h, said = held(some), []
    rebuild(URL, h)
    runs = h.runs("freezegun")
    assert [r.whole for r in read(URL, "freezegun")] == [r.whole for r in runs]
    assert check(URL, runs, judge(runs), "freezegun", said.append), said
    assert "The run table alone gives the same answer." in said
