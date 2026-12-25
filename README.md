# Shrug

**Work in progress for [ContextCon](https://www.hackerearth.com/challenges/hackathon/contextcon-remember-everything/), theme 01: One Memory, Every Coding Agent.**

Your coding agent sees a test fail, says "unrelated to my change", runs it again and moves on. So does the next one.
Shrug keeps those shrugs in one shared [Meko](https://github.com/yugabyte/meko) memory until they point at a cause, and hands the next agent a command that proves it.

## What runs today

```sh
uv sync                                  # Python 3.10 or newer
uv run shrug run -- pytest tests         # runs pytest unchanged, leaves a run card in .shrug/cards.jsonl
```

A run card holds which test files ran in which order, what each test did, and the conditions of the run. It never holds environment values, file contents or paths with a user name.

## Evidence so far

- [`data/runs/freezegun-script.jsonl`](data/runs): 60 runs of the [`freezegun`](https://github.com/spulec/freezegun) test suite at `92d61b3`, in 60 shuffled orders, made by a script.
- [`evidence/spike/`](evidence/spike): logs of the first experiments.

Apache-2.0.
