# Evidence: the README, checked

| File | What it shows |
|---|---|
| `tests.log` | The last full run, 26 December, in Linux containers (`scripts/ci_local.sh`): formatting, lint, types and tests on Python 3.10, 3.12 and 3.14 (203 passed, 8 skipped on each), then the web page. The 8 skipped tests need a database; they passed on YugabyteDB the same day ([`../p1c/tests.log`](../p1c/tests.log)) and were not run again, since `src/` and `tests/` have not changed. |
| `walk.log` | The README's steps without a key, run in a clean container from a fresh clone of this repository (from a local copy, since it is not public yet): 2 failed, "15352 days", then "Same cause … 3 of 3 with it, 0 of 3 without". |
