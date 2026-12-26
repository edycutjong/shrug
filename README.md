# Shrug

**Once somebody has proven why a test fails at random, your coding agents can look the answer up instead of guessing again.**

A test is a small check that runs after every change. Some fail now and then for no visible reason. Today an agent says "unrelated to my change", runs the tests again and moves on. So does the next one. Shrug keeps those shrugs in one shared [Meko](https://github.com/yugabyte/meko) memory until they point at a cause. A command proves the cause, a person approves it, and the next agent gets the answer instead of a mystery, in Claude Code or in Cursor.

**[shrug.edycu.dev](https://shrug.edycu.dev)**: run the leaked clock in your browser and read who shrugged. No login, no key.

*Built for [ContextCon](https://www.hackerearth.com/challenges/hackathon/contextcon-remember-everything/), theme 01: One Memory, Every Coding Agent.*

## What happened when we tried it

One project ([`freezegun`](https://github.com/spulec/freezegun)), one cause, two coding tools, small numbers. `freezegun` is our **development data**: the rule for naming a suspect was built on earlier runs of it. Everything is in [`evidence/p1b/`](evidence/p1b/README.md), the losses too.

- **Without help:** 7 agents met a failure and finished their ticket. None named the cause. 5 said "flaky" or "not mine", which was true and helped nobody after them. 2 ran the tests again until they passed.
- **Pooled:** the 82 runs of 12 agents name the right test file. Alone, 10 of the 12 had too few runs to name anything. How many runs it takes depends on which: drawn at random, 16 runs are right 57% of the time, 30 runs 80%, and up to 4% name a wrong file. A wrong name is what the next step is for.
- **Proven:** a command of two tests fails 20 of 20 times with the cause and 0 of 20 without it.
- **Known:** with the approved cause in Meko, 7 of 7 Cursor sessions on a small ticket named it and checked it, and so did 2 of 2 Claude Code sessions. Without it, 0 of 5. In three of the nine Shrug's own answer came too late, and the agent found the proven cause by searching Meko itself.
- **Learned once:** a decision made with Claude Code was followed by Cursor on the next ticket in 2 of 2 rounds. The ticket didn't mention it; the rule text tells agents to search the team's memory first. Without Meko, in 0 of 3.

In these runs a script gave the maintainer's yes. Shrug's records say "simulated".

An agent can find this cause alone. Told to look, a lone model named it in 5 of 5 tries on `freezegun` ([the tries](evidence/spike/lone-model.jsonl)). On a bigger ticket two of three sessions without Meko named the test file too, one of them after 2 test runs, and proved nothing. The point is that the next agent starts from zero again, unless somebody proves it once and it stays known.

## Against the rivals

Method and thresholds fixed before the first run ([`docs/method.md`](docs/method.md), later changes labelled there). Every table, losses included: [`bench/RESULTS.md`](bench/RESULTS.md), rebuilt by `python bench/table.py`.

- **The next agent** (48 sessions, one small model, the open-source Meko run locally): with no team memory 9 of 16 named the cause and 2 of 16 showed it with a command; with the same text in a file in git, 12 and 7; with Meko, 11 and 8. **The file wins on naming.** Agents with no memory waved a failure away with nothing shown in 8 sessions of 16; with the file 2, with Meko 4.
- **Search:** on these texts Meko's search did **not** beat PostgreSQL full-text search (the right cause first for 42 of 66 failures against 51). So we don't say "found by meaning".
- **"Not my change":** on 33 verdicts from 11 changes (5 real breaks, 6 innocent), re-running waved through 15 of 15 real breaks and "it fails on main too" 12. `shrug excuse` waved through 7, blamed 0 of 18 innocent changes and gave no answer 11 times. Of the 7: 3 are a mistake in our own list, 3 a blind spot we wrote down beforehand, and in 1 the change broke other tests, which `excuse` listed but still exited 0 (it exits 3 now).
- **A strong model alone,** told to look, finds this kind of cause cheaply. Shrug's gain is that the next agent doesn't have to.

## How it works

| Step | Command | What it does | Where Meko comes in |
|---|---|---|---|
| Shrug | `shrug run -- pytest tests` | your command, its own output and exit code, and a run card: which tests ran in which order, and how each ended | the card and the agent's own words go into a conversation |
| Pool | `shrug pool` | asks of every condition: do tests fail more often after it? Arithmetic only | reads every agent's runs back |
| Prove | `shrug prove` | 20 runs with the suspect, 20 without, then looks for the shortest command | the case file is a versioned artifact |
| Approve | `shrug approve 1` | runs the command again, then shares the cause | promoted memory, and a document in the knowledge base |
| Know | `shrug run`, then `shrug check 1 --test <the failing test>` | another agent, another failing test: it is told the cause and checks it in seconds | search by the failure, open the case file |
| Withdraw | `shrug recheck 1`, `shrug retire 1` | the first says whether the cause still holds, the second withdraws it and searches again to be sure it is gone | delete, then search |

Also: `shrug share` for a team decision, `shrug gaps` for failures nobody could explain (from Meko's self-learning log), `shrug why 1` for the trail behind a case.

**No model decides what is true.** Statistics name a suspect, the paired experiment proves it, a person approves it. The rules for naming and proving a cause, with every threshold, were written down before the first benchmark, and later changes are listed with their date: [`docs/method.md`](docs/method.md).

Without Meko the tests run as always, and each agent is on its own. What could not be sent is sent later. A record that Meko refuses three times while it takes others stays in `.shrug/` and is not sent again.

## Try it

```sh
uv sync                                  # Python 3.10 or newer
uv run shrug run -- pytest tests         # works without Meko: leaves a run card in .shrug/
```

For the shared part you need a Meko key and a datapack, as environment variables or in `~/.config/meko/meko.env`: [`.env.example`](.env.example) lists them. For your agents: [`integrations/`](integrations/README.md), with the rule text and the list of what they may call.

Shrug must be installed in the environment your tests run in. If it isn't, the tests run as usual and Shrug says that there is no card.

## What leaves your machine

A card holds which tests ran in which order and how each ended, pytest's exit code, the versions of Python and its packages, commit and branch, and a few conditions such as time zone and number of workers. It holds no file contents. A test that was interrupted, or never started, is not on it. With a plugin that retries failed tests, the first attempt counts.

With Meko on, these go there too: the names of the project, the tool and the agent, your test command, the sentence in which the agent waves the failure away, its private guess if it makes one, and its `Used:` line. When Shrug asks about a failure: the error type and first line, the test's name and file, and on a second try the files that ran before it; or the start of the log you give to `shrug ask`. Its answers and the verdicts of `check` and `excuse`, with test names, go there too. When you prove a cause, its case file (test names, commands, counts, error lines), already before you approve it; and after that the text you approve. Before anything is sent, Shrug masks home folders, e-mail addresses, logins inside addresses, keys in [the formats it knows](src/shrug/scrub.py), and the values of environment variables whose name contains key, token, secret, pass or credential (6 characters or more). It does not recognise other secrets.

## Tests

166 Python tests: 158 pass on Python 3.10, 3.12 and 3.14, and the 8 that need a database pass on YugabyteDB. Most of the flow runs against a stand-in for Meko ([`tests/fake_meko.py`](tests/fake_meko.py)); what ran on the real Meko Cloud is in [`evidence/p1b/`](evidence/p1b/README.md). Last full run: [`tests.log`](evidence/p1b/tests.log).

```bash
uv run pytest                            # the database tests are skipped without SHRUG_TEST_DB
bash scripts/ci_local.sh                 # the same steps as CI, in containers
```

Apache-2.0.
