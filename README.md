# Shrug

**When a test fails at random, your coding agent already knows why, because another agent met it before.**

Today it says "unrelated to my change", runs the tests again and moves on. So does the next one. Shrug keeps those shrugs in one shared [Meko](https://github.com/yugabyte/meko) memory until they point at a cause. A command proves the cause, a person approves it, and the next agent gets the answer instead of a mystery, in any tool.

*Work in progress for [ContextCon](https://www.hackerearth.com/challenges/hackathon/contextcon-remember-everything/), theme 01: One Memory, Every Coding Agent.* The command line works today. The web page, `shrug excuse` and the benchmark are not built yet.

## What happened when we tried it

One project ([`freezegun`](https://github.com/spulec/freezegun)), two coding tools, small numbers. Everything is in [`evidence/p1b/`](evidence/p1b/README.md), the losses too.

- **Without help:** 7 agents met a failure and finished their ticket. None named the cause. 2 ran the tests again until they passed, and did not mention it.
- **Pooled:** the runs of 12 agents name the right test file from run 12 on. Alone, 10 of the 12 had too few runs to name anything.
- **Proven:** a command of two tests fails 20 of 20 times with the cause and 0 of 20 without it.
- **Known:** with the approved cause in Meko, 6 of 6 Cursor sessions named it and checked it. Without it, 0 of 4.
- **Learned once:** a decision made with Claude Code was followed by Cursor on the next ticket in 2 of 2 rounds, unprompted. Without Meko, in 0 of 3.

In these runs a script gave the maintainer's yes. Shrug's records say "simulated".

A strong model that is told to look finds this cause alone, for a few cents. The point is that nobody tells it to look, and that the next one doesn't have to.

## How it works

| Step | Command | What it does | Where Meko comes in |
|---|---|---|---|
| Shrug | `shrug run -- pytest tests` | your command, its own output and exit code, and a run card: which tests ran in which order, and how each ended | the card and the agent's own words go into a conversation |
| Pool | `shrug pool` | asks of every condition: do tests fail more often after it? Arithmetic only | reads every agent's runs back |
| Prove | `shrug prove` | 20 runs with the suspect, 20 without, then looks for the shortest command | the case file is a versioned artifact |
| Approve | `shrug approve 1` | runs the command again, then shares the cause | promoted memory, and a document in the knowledge base |
| Know | `shrug run`, `shrug check 1` | another agent, another failing test: it is told the cause and checks it in seconds | search by the failure, open the case file |
| Withdraw | `shrug recheck 1`, `shrug retire 1` | a cause that no longer holds goes away, and Shrug asks again to be sure | delete, then search |

Also: `shrug share` for a team decision, `shrug gaps` for failures nobody could explain (from Meko's self-learning log), `shrug why 1` for the trail behind a case.

**No model decides what is true.** Statistics name a suspect, the paired experiment proves it, a person approves it. The rules, with every threshold, were written down before the first benchmark: [`docs/method.md`](docs/method.md).

Without Meko the tests run as always, and each agent is on its own. Nothing is lost: what could not be sent is sent later.

## Try it

```sh
uv sync                                  # Python 3.10 or newer
uv run shrug run -- pytest tests         # works without Meko: leaves a run card in .shrug/
```

For the shared part you need a Meko key and a datapack: copy [`.env.example`](.env.example). For your agents: [`integrations/agent-rule.md`](integrations/agent-rule.md).

Shrug must be installed in the environment your tests run in. If it isn't, the tests run as usual and Shrug says that there is no card.

## What leaves your machine

A card holds which tests ran in which order and how each ended, pytest's exit code, the versions of Python and its packages, commit and branch, and a few conditions such as time zone and number of workers. It holds no file contents. A test that was interrupted, or never started, is not on it. With a plugin that retries failed tests, the first attempt counts.

With Meko on, these go there too: your test command, the sentence in which the agent waves the failure away, the first line of an error message when Shrug asks about it, and the text of an approved cause. Before that, Shrug masks home folders, e-mail addresses, logins inside addresses, keys in [the formats it knows](src/shrug/scrub.py), and the values of environment variables whose name contains key, token, secret, pass or credential (6 characters or more). It does not recognise other secrets.

## Tests

TESTS

Apache-2.0.
