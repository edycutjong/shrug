# Contributing

## Set up

Python 3.10 or newer, [uv](https://docs.astral.sh/uv/) and git. No Meko key is needed: the tests use a stand-in ([`tests/fake_meko.py`](../tests/fake_meko.py)).

```bash
git clone https://github.com/edycutjong/shrug && cd shrug
uv sync
uv run pytest                                  # the Python tests
uv run ruff format --check . && uv run ruff check . && uv run mypy
cd web && pnpm install && pnpm lint && pnpm typecheck && pnpm test && pnpm build && pnpm e2e
```

`bash scripts/ci_local.sh` runs most of CI's steps in containers, on the committed files.

## Before a pull request

- A change in behaviour comes with a test. A bug fix comes with the test that failed before it.
- The suite has to pass in any file order: `uv run scripts/shuffled_suite.sh 1 3` runs it three times, shuffled, under Shrug.
- The thresholds in [`docs/method.md`](../docs/method.md) were fixed before the benchmarks. A change to them is written there beside the original, with the date.
- A number in a document comes with the file it was measured in.
- `evidence/` holds scripts and logs exactly as they ran. Don't tidy them.

## A flaky failure

That is our subject. Please send the seed, the command and the run's card from `.shrug/cards.jsonl` (read it first: it holds your test names).
