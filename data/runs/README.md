# Recorded runs

All made by a script on 25 December 2026, not by coding agents: the whole test suite of [`spulec/freezegun`](https://github.com/spulec/freezegun) at commit `92d61b3`, in a container without network, with Python 3.12, pytest 9.2.0 and a limit of 5 seconds per test.

| File | What |
|---|---|
| `freezegun-script.jsonl` | 60 runs, one per line, shuffled by `pytest-random-order` 1.2.0 with bucket `module` and seeds 1 to 60 |
| `freezegun-default-order.jsonl` | one run in the suite's own order: no failure |

`results` is the order in which the tests ran, with what each one did. `timeouts` names the tests stopped by the 5-second limit: 12 of the 260 failures, in two asyncio tests that reach the limit when they run while the clock is frozen.

Made with [`evidence/spike/`](../../evidence/spike): `dk.sh` starts the container, `runs60.sh` and `recp.py` record, `to_runs.py` turns `freezegun-60-raw.jsonl.gz` into the files here.
