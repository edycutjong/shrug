import dataclasses

import pytest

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
