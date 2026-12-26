# Security policy

## Reporting

Please don't open a public issue for a vulnerability. Report it privately through [the Security tab](https://github.com/edycutjong/shrug/security/advisories/new). Only the latest `main` is supported.

## What leaves your machine

Nothing, unless `MEKO_API_KEY` and `SHRUG_DATAPACK` are set. With them, Shrug sends to your Meko datapack:

- a run card per test run: test names and outcomes, a fixed list of conditions, commit, branch, tool and agent name, versions of the installed packages, and the command you typed;
- what an agent or a person said about a failure, and what Shrug answered;
- approved causes, their case files and the documents you upload.

Test output and the error messages of your runs stay in `.shrug/` in your checkout, with one exception: an approved case says what the failure looks like, with the failing test's name, the error type and the first line of the error. Before anything is stored or sent, known key formats, the values of variables named like secrets, e-mail addresses and home folders are masked ([`src/shrug/scrub.py`](../src/shrug/scrub.py)). **A secret in another shape is not recognised**, for example one written into a test name.

## What Shrug runs

`shrug run` runs whatever follows `--`. `shrug check`, `prove` and `excuse` run your tests again. Give an agent only the permissions in [`integrations/README.md`](../integrations/README.md), or run the tests in the container it describes. Those lists are a guard rail, not a wall: an agent with a free shell and your Meko key can ask Meko for anything.

## Known limits

Agents that share one Meko key can read each other's private notes. `shrug excuse` is not a safety gate. Both are measured in the [README](../README.md).
