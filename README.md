# Shrug

**Work in progress for [ContextCon](https://www.hackerearth.com/challenges/hackathon/contextcon-remember-everything/), theme 01: One Memory, Every Coding Agent.**

Your coding agent sees a test fail, says "unrelated to my change", runs it again and moves on. So does the next one.
Shrug will keep those shrugs in one shared [Meko](https://github.com/yugabyte/meko) memory until they point at a cause, and hand the next agent a command that proves it. **That part is not built yet.** What runs today is the recorder.

## What runs today

```sh
uv sync                                  # Python 3.10, 3.12 and 3.14 are tested
uv run shrug run -- pytest tests         # your pytest command, its own output and exit code, and a run card in .shrug/cards.jsonl
```

A run card holds which tests ran in which order, what each one did, the versions of Python and its packages, the commit and branch, and a few conditions such as time zone and number of workers.
It holds no file contents. Home folders, e-mail addresses, keys and the values of secret-looking environment variables are masked in every name before the card is written.

## Evidence so far

- [`data/runs/`](data/runs): 60 shuffled runs of the [`freezegun`](https://github.com/spulec/freezegun) test suite, made by a script.
- [`evidence/spike/`](evidence/spike): the first experiments, with their scripts and logs.

Apache-2.0.
