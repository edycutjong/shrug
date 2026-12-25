"""What YugabyteDB may ask of a client. The database itself is not needed here."""

import psycopg
import pytest

from shrug.table import again


@pytest.mark.parametrize(("times", "works"), [(0, True), (3, True), (4, False)])
def test_a_transaction_is_run_again_when_the_database_asks_for_it(monkeypatch, times, works):
    monkeypatch.setattr("time.sleep", lambda _: None)
    left = [0] * times

    @again
    def work(answer: str) -> str:
        if left:
            left.pop()
            raise psycopg.errors.SerializationFailure("Restart read required")
        return answer

    if works:
        assert work("done") == "done" and not left
    else:
        with pytest.raises(psycopg.errors.SerializationFailure):
            work("done")


def test_any_other_error_is_not_repeated():
    calls = []

    @again
    def work() -> None:
        calls.append(1)
        raise ValueError

    with pytest.raises(ValueError):
        work()
    assert calls == [1]
