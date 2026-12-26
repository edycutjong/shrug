# Security policy

## Reporting

Please don't open a public issue for a vulnerability. Report it privately through [the Security tab](https://github.com/edycutjong/shrug/security/advisories/new). Only the latest `main` is supported.

## What leaves your machine

Shrug talks to Meko only when a key and a datapack are set, in the environment (`MEKO_API_KEY`, `SHRUG_DATAPACK`) or in `~/.config/meko/meko.env`. `SHRUG_MEKO=off` switches it off. With Meko on, these go to your datapack:

- a run card per test run: which tests ran in which order and how each ended, pytest's exit code, the versions of Python and its packages, commit and branch, and a fixed list of conditions such as time zone and number of workers;
- the names of the project, the tool and the agent, a session id, and your test command;
- when Shrug asks about a failure: the error type and first line, the test's name and file, and on a second try the files that ran before it; or the start of the log you give to `shrug ask`;
- what an agent says about a failure, its private guess, the line in which it says which memory it used, and Shrug's answers and verdicts;
- when a maintainer proves a cause, its case file (test names, commands, counts, error lines), already before approval; then the approved text, and the documents you upload.

With `SHRUG_DB` set, `shrug pool` and `shrug rebuild` write run records into the database you name there.

Full test output stays in `.shrug/` in your checkout. Before anything is sent, home folders, e-mail addresses, logins inside addresses, keys in known formats and the values of variables named like secrets are masked ([`src/shrug/scrub.py`](../src/shrug/scrub.py)). **A secret in another shape is not recognised**, for example one inside an error line.

## What Shrug runs

`shrug run` runs whatever follows `--`. `shrug check`, `prove` and `excuse` run your tests again. Give an agent only the permissions in [`integrations/README.md`](../integrations/README.md), or run the tests in the container it describes. Those lists are a guard rail, not a wall: an agent with a free shell and your Meko key can ask Meko for anything.

## Known limits

Agents that share one Meko key can read each other's private notes. `shrug excuse` is not a safety gate. Both are measured in the [README](../README.md).
