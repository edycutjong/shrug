# Contributing

## Set up

Python 3.10 or newer, [uv](https://docs.astral.sh/uv/) and git; for the web page also Node 22 and pnpm. No Meko key is needed: the tests use a stand-in ([`tests/fake_meko.py`](../tests/fake_meko.py)).

```bash
git clone https://github.com/edycutjong/shrug && cd shrug
uv sync
uv run pytest                                  # the Python tests
uv run ruff format --check . && uv run ruff check . && uv run mypy
cd web && pnpm install && pnpm exec playwright install chromium
pnpm lint && pnpm typecheck && pnpm test && pnpm build && pnpm e2e
```

`bash scripts/ci_local.sh` runs lint, types, tests and the web build in containers, on the committed files.

## Before a pull request

- A change in behaviour comes with a test. A bug fix comes with the test that failed before it.
- The suite has to pass in any file order: `uv run scripts/shuffled_suite.sh 1 3` runs it three times, shuffled, under Shrug.
- The thresholds in [`docs/method.md`](../docs/method.md) were fixed before the benchmarks. A change to them is written there beside the original, with the date.
- A number in a document comes with the file it was measured in.
- `evidence/` holds scripts and logs exactly as they ran. Don't tidy them.

## A flaky failure

That is our subject. Please send the seed, the command and the run's line from `.shrug/cards.jsonl`. **Read it first and cut what is private:** it holds your test names, your command and every error message, and only secrets of a known shape are masked.
