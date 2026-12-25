# Recorded runs

`freezegun-script.jsonl`: 60 runs of the whole test suite of [`spulec/freezegun`](https://github.com/spulec/freezegun) at commit `92d61b3`, one line per run. Made by a script on 25 December 2026, not by coding agents, in a container without network: Python 3.12, pytest 9.2.0, `pytest-random-order` 1.2.0 with bucket `module` and seeds 1 to 60, and a limit of 5 seconds per test (some tests hang when the clock stays frozen).

`results` is the order in which the tests ran, with what each one did. In its own default order the suite passed.
The scripts are in [`evidence/spike/`](../../evidence/spike).
