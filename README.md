# Shrug

**Work in progress for [ContextCon](https://www.hackerearth.com/challenges/hackathon/contextcon-remember-everything/), theme 01: One Memory, Every Coding Agent.**

Your coding agent sees a test fail, says "unrelated to my change", runs it again and moves on. So does the next one.
Shrug will keep those shrugs in one shared [Meko](https://github.com/yugabyte/meko) memory until they point at a cause, and hand the next agent a command that proves it. **That part is not built yet.** What runs today is the recorder.

## What runs today

```sh
uv sync                                  # Python 3.10, 3.12 and 3.14 are tested
uv run shrug run -- pytest tests         # your pytest command, its own output and exit code, and a run card in .shrug/cards.jsonl
```

Shrug must be installed in the environment your tests run in. If it isn't, the tests run as usual and Shrug says that there is no card.

A run card holds which tests ran in which order, what each one did, pytest's exit code, the versions of Python and its packages, the commit and branch, and a few conditions such as time zone and number of workers.
A test that was interrupted, or never started, is not on it. With a plugin that retries failed tests, the first attempt counts.

A card holds no file contents. Before it is written, Shrug masks these in the names of tests, project, branch, tool and agent: home folders, e-mail addresses, logins inside addresses, keys in [the formats it knows](src/shrug/scrub.py), and the values of environment variables whose name contains key, token, secret, pass or credential (6 characters or more). It does not recognise other secrets.

## Evidence so far

- [`data/runs/`](data/runs): 60 shuffled runs of the [`freezegun`](https://github.com/spulec/freezegun) test suite, made by a script.
- [`evidence/spike/`](evidence/spike): the first experiments, with their scripts and logs.

Apache-2.0.
