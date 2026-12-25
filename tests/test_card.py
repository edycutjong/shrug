import dataclasses

import pytest

from shrug import memory
from shrug.card import BadCard, Block, Card, Result, group, run_id, seal, ungroup, unseal

RUN = [
    Result("tests/test_a.py::test_one", "passed"),
    Result("tests/test_a.py::test_two[x y]", "failed"),
    Result("tests/test_b.py::T::test_three", "skipped"),
    Result("tests/test_a.py::test_four", "error"),
]


def card(**change: object) -> Card:
    c = Card(
        project="demo", commit="c1", tree="t1", branch="main", tool="claude-code", agent="a1",
        started="2026-12-25T00:00:00+00:00", seconds=1.5, uid="u1", exit_code=1,
        workers={"main": group(RUN)}, order_seed="7",
    )  # fmt: skip
    return dataclasses.replace(c, **change)  # type: ignore[arg-type]


def test_grouping_keeps_the_order_even_when_a_file_comes_back() -> None:
    blocks = group(RUN)
    assert [b.file for b in blocks] == ["tests/test_a.py", "tests/test_b.py", "tests/test_a.py"]
    assert blocks[0] == Block("tests/test_a.py", ("test_one", "test_two[x y]"), ".F")
    assert ungroup(blocks) == RUN


def test_a_sealed_card_survives_inside_other_text() -> None:
    c = card()
    assert unseal(f"1 failed\nsaid something\n{seal(c)}\nmore text") == c


def test_the_same_card_has_the_same_id_and_any_change_gives_another() -> None:
    assert run_id(card()) == run_id(card())
    assert run_id(card()) != run_id(card(seconds=1.6))


@pytest.mark.parametrize(
    "spoil",
    [
        lambda t: t[:-20],
        lambda t: t.replace('"branch":"main"', '"branch":"evil"'),
        lambda t: t.replace("shrug-card/1", "shrug-card/9"),
        lambda t: "no card here",
    ],
)
def test_a_cut_changed_or_unknown_card_is_rejected(spoil) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(BadCard):
        unseal(spoil(seal(card())))


def test_failures_are_failed_and_error_only() -> None:
    assert [r.test for r in card().failures()] == [
        "tests/test_a.py::test_two[x y]",
        "tests/test_a.py::test_four",
    ]


def test_the_card_of_a_big_suite_travels_in_parts() -> None:
    many = [Result(f"tests/test_{i // 50}.py::test_a_rather_long_name_{i}", "passed") for i in range(5000)]
    big = card(workers={"main": group([*many, *RUN])})
    entries = memory.run_entries(big, "pytest")
    assert len(entries) > 1 and len({e["seed"] for e in entries}) == len(entries)
    assert all(len(e["output"]) < 64_000 for e in entries)
    h = memory.Harvest()
    for i, e in enumerate(reversed(entries)):  # Meko may give them back in any order, or twice
        for _ in range(2):
            h.add("c", f"m{i}", e["input"], e["output"])
    assert h.cards == {run_id(big): big} and not h.parts and not h.rejected

    h = memory.Harvest()
    for e in entries[1:]:
        h.add("c", "m", e["input"], e["output"])
    assert not h.cards and "1 cards with a part missing" in str(h)
    h.add("c", "m", "", entries[0]["output"].replace("demo", "fake"))
    assert not h.cards and h.rejected == 1, "a changed part spoils the card, it does not change it"


def test_a_quoted_part_does_not_spoil_the_card() -> None:
    many = [Result(f"tests/test_{i // 50}.py::test_a_rather_long_name_{i}", "passed") for i in range(3000)]
    big = card(workers={"main": group(many)})
    entries = memory.run_entries(big, "pytest")
    h = memory.Harvest()
    quoted = entries[0]["output"].split("\n", 1)[1][:200]
    h.add("c", "m", "what is this?", f"An agent\nquotes this:\n{quoted}\n")
    for e in entries:
        h.add("c", "m", e["input"], e["output"])
    assert h.cards == {run_id(big): big} and not h.parts
    assert h.rejected == 1, "the quote is no card, and is counted as such"


def test_a_small_card_stays_one_record() -> None:
    (one,) = memory.run_entries(card(), "pytest")
    assert one["seed"] == run_id(card()) and memory.PART not in one["output"]
