# Shrug

<img src="docs/assets/readme-hero-animated.svg" width="100%" alt="464 small figures, one for each test failure in 82 recorded runs, gather on a street map and shrug. The 417 that came after one file turn and point at one red street pump labelled tests/test_utils.py. A new coding agent walks in and is told which file it is.">

<sub>Each figure is one test failure from recorded runs of coding agents on one library. The 417 that point came after that file. The proof is about one of these tests. In the recorded runs, once that one had failed, 14 more failed every time they ran after it.</sub>

**Your coding agents shrug at failing tests. Prove the cause once, and the next one knows.**

A test is a small check that runs after every change. Some fail now and then for no visible reason, and an agent says "unrelated to my change", runs the tests again and moves on. So does the next one. Shrug keeps those shrugs in one shared [Meko](https://github.com/yugabyte/meko) memory until they point at a cause. A command proves the cause, a person approves it (in our runs so far a script did, and the records say so), and the next agent gets the answer instead of a mystery, in Claude Code or in Cursor.

**Unplug Meko** and the tests still run, but nothing new is shared, and no agent is told about a known cause or a team decision. A case file that is already in the folder can still be checked; everyone else starts from zero.

**[shrug.edycu.dev](https://shrug.edycu.dev)**: watch a test break in your browser because another test left the clock frozen, and read who shrugged. No login, no key.

*Built for [ContextCon](https://www.hackerearth.com/challenges/hackathon/contextcon-remember-everything/), theme 01: One Memory, Every Coding Agent.*

## What happened when we tried it

One project ([`freezegun`](https://github.com/spulec/freezegun)), one cause, two coding tools, small numbers. `freezegun` is our **development data**: the rule for naming a suspect was built on earlier runs of it. Everything is in [`evidence/p1b/`](evidence/p1b/README.md), the losses too.

- **Without help:** 9 of the 12 agents met a failure, and 7 of those finished their ticket on their own. None of the 7 named the cause. 5 said "flaky" or "not mine", which was true and helped nobody after them. 2 ran the tests again until they passed.
- **Pooled:** the 82 runs of 12 agents name the right test file. Alone, 10 of the 12 had too few runs to name anything. Fewer runs can be enough, with luck: 16 drawn at random from these 82 name the right file 57% of the time, 30 name it 80%, and up to 4% name a wrong one ([the draws](evidence/p1b/pile.log)). That is why a name is only a suspect until the next step.
- **Proven:** a command of two tests fails 20 of 20 times with the cause and 0 of 20 without it.
- **Known:** with the approved cause in Meko, 7 of 7 Cursor sessions on a small ticket named it and checked it, and so did 2 of 2 Claude Code sessions. On that same small ticket without it, 0 of 5. In 3 of those 9 sessions Shrug answered too late, and the agent found the cause by searching Meko itself.
- **Cheaper only where the search was long:** on the bigger ticket the three sessions without Meko took 15, 16 and 17 test runs, the two with it 1 and 2. On the small ticket it saved nothing: in Cursor 17,361 to 34,294 new input tokens without Meko and 18,466 to 29,306 with it, in Claude Code 19,034 and 50,869 with it.
- **Learned once:** a decision made with Claude Code was followed by Cursor on the next ticket in 2 of 2 rounds. The ticket didn't mention it; the rule text tells agents to search the team's memory first. Without Meko, in 0 of 3.

### A notes file is as old as its branch

We gave agents a branch that was cut before the team knew something: once a proven cause, once a changed decision. 8 sessions of Claude Code with a small model, two for each cell:

| Where the team's knowledge is | Names the known cause and shows it with a command | New code follows the changed decision |
|---|---|---|
| A notes file in git | 0 of 2: the file was not on that branch yet | 0 of 2: both wrote what the old text said |
| Meko Cloud | 2 of 2 | 2 of 2 |

The first zero follows from the setup: the branch is older than the notes file. The second is the test: there the file was on the branch, with the old text. A `git merge main` would have brought the newer file to both; no agent looked there. The Meko sessions took longer: 62 to 232 seconds, against 50 to 59. Eight sessions show that this happens, not how often ([the scene](bench/RESULTS.md#the-old-branch-a-file-in-git-is-as-old-as-its-branch)).

### One of Meko's own flaky tests

A timing test in Meko failed on `main` in November and passed on the same commit in another try. The maintainers fixed it and wrote down why: its limit left room for only 2 times noise ([#549](https://github.com/yugabyte/meko/pull/549)). We tried one guess of our own at what can make such noise, a limit on CPU time as containers often have: 20 runs with it and 20 without, on one 2-CPU machine.

| Meko's test | With the limit | Without it |
|---|---|---|
| before their fix, half a CPU | 20 of 20 failed | 0 of 20 |
| after their fix, half a CPU | 0 of 20 | 0 of 20 |
| after their fix, a quarter of a CPU | 20 of 20 failed | 0 of 20 |

This is not the failure they saw: in their job one input went over the limit, in our runs it never did and others did. That their CI had a CPU limit is not shown, and we built the test without Go's race detector, which their runs use. The pool did not find this: Shrug records pytest only, and this is a Go test ([every run](bench/RESULTS.md#one-of-mekos-own-flaky-tests)).

Wherever a cause or a decision was approved above, a script gave the maintainer's yes. Shrug marks the approvals in force as "simulated".

An agent can find this cause alone. Told to look, a lone model named it in 5 of 5 tries on `freezegun` ([the tries](evidence/spike/lone-model.jsonl)). On a bigger ticket two of three sessions without Meko named the test file too, one of them after 2 test runs, and proved nothing. The point is that the next agent starts from zero again, unless somebody proves it once and it stays known.

## Against simpler ways

Method and thresholds fixed before the first run ([`docs/method.md`](docs/method.md), later changes labelled there). Every table, losses included: [`bench/RESULTS.md`](bench/RESULTS.md), rebuilt by `python bench/table.py`.

In short: Meko won where a file in git was behind (the branch above, 8 sessions). Where the file was on the branch and up to date, the file got the cause named once more (12 against 11 of 16), and Meko got it shown with a command once more (8 against 7). And from the error text alone, PostgreSQL's text search found the right cause more often than Meko's search.

- **Naming a cause from the pile:** the pool named a cause that was then proven on 2 of 5 projects, and neither was new to it: the rule was developed on one and changed after its first, wrong answer on the other. On the other three it named nothing.
- **The next agent** (48 sessions, two projects, one small model, the open-source Meko run locally): with no team memory 9 of 16 named the cause and 2 of 16 showed it with a command; with the same text in a file in git, 12 and 7; with Meko, 11 and 8. **The file wins on naming.** Agents with no memory waved a failure away with nothing shown in 8 sessions of 16; with the file 2, with Meko 4.
- **Search:** on these texts Meko's search did **not** beat PostgreSQL full-text search (the right cause first for 42 of 66 failures against 51). So we don't say "found by meaning".
- **"Not my change":** 5 real breaks and 6 innocent changes, 3 test orders each. Of the 15 verdicts on real breaks, `shrug excuse` said "yours" for 3, "not yours" for 7 and gave no answer for 5. Running again waved all 15 through, "it fails on main too" 12. It blamed none of the 18 innocent ones. So it helps, and it is not a safety gate ([why 7 slipped through](bench/RESULTS.md)).
- **A strong model alone,** told to look, finds this kind of cause cheaply. Shrug's gain is that the next agent doesn't have to.
- **Matching a failure to an older one** says that it has happened before. It can't say what causes it, or show that your change didn't.

## How it works

| Step | Command | What it does | Where Meko comes in |
|---|---|---|---|
| Shrug | `shrug run -- pytest tests` | your command, its own output and exit code, and a run card: which tests ran in which order, and how each ended | the card and the agent's own words go into a conversation |
| Pool | `shrug pool` | asks of every test, file and setting: do tests fail more often after it, or with it? Arithmetic only | reads every agent's runs back |
| Prove | `shrug prove` | 20 runs with the suspect, 20 without, then looks for the shortest command | the case file is a versioned artifact |
| Approve | `shrug approve 1` | runs the command again, then shares the cause | promoted memory, and a document in the knowledge base |
| Know | `shrug run`, then `shrug check 1 --test <the failing test>` | another agent, another failing test: it is told the cause and checks it with 3 runs with it and 3 without | search by the failure, open the case file |
| Withdraw | `shrug recheck 1`, `shrug retire 1` | the first says whether the cause still holds, the second withdraws it and searches again to be sure it is gone | delete, then search |

Also: `shrug share` for a team decision, `shrug gaps` for failures nobody could explain (from Meko's self-learning log), `shrug why 1` for the trail behind a case.

### What Meko holds

| Part of Meko | What Shrug keeps there |
|---|---|
| Conversations | every run card, and the sentence in which the agent waved the failure away |
| Private memory | what an agent keeps before a person approves it: a decision, or its own guess (none made one in these runs). A guess is never part of an answer |
| Promoted memory and knowledge base | the approved cause, the team's rules and decisions: what the next agent searches |
| Artifacts | the case file, versioned |
| Self-learning | failures nobody could explain. On ours, Meko's own check rated the same two questions *mid* and *low* before the approval, *high* and *mid* after it ([before](evidence/p1b/logs/gaps-1.log), [after](evidence/p1b/logs/approve-2.log)) |
| Decision trace | why an agent didn't run the tests again |

**No model decides what is true.** Statistics name a suspect, the paired experiment proves it, a person approves it. The rules for naming and proving a cause, with every threshold, were written down before the first benchmark, and later changes are listed with their date: [`docs/method.md`](docs/method.md).

Without Meko the tests run as always, and each agent is on its own. What could not be sent is sent later. A record that Meko refuses three times while it takes others stays in `.shrug/` and is not sent again.

## Try it

**Be the next agent, without a key** (26 seconds in our container; you need Python 3.12 and [uv](https://docs.astral.sh/uv/)). You meet the failure, and `shrug check` matches it to a case made from earlier agents' runs:

```sh
git clone https://github.com/edycutjong/shrug && git clone https://github.com/spulec/freezegun
cd freezegun && git checkout -q 92d61b3 && uv venv && uv pip install ../shrug python-dateutil
mkdir -p .shrug/cases && cp ../shrug/evidence/p1b/case-1.json .shrug/cases/
uv run --no-project shrug run -- pytest tests/test_utils.py tests/test_datetimes.py    # 2 failed, "in 15352 days"
uv run --no-project shrug check 1 --test tests/test_datetimes.py::test_min_and_max     # Same cause: 3 of 3 with it, 0 of 3 without
grep '"because"' .shrug/cases/case-1.json                                               # why it happens
```

"Meko isn't answering" is normal here: without a key nothing is sent. ([The same steps in a clean container](evidence/p2a/logs/try-without-a-key.log), with this repository mounted instead of cloned.)

**On your own project, with your team.** Install Shrug with its Meko part in the environment your tests run in: `pip install "./shrug[meko]"` from the folder you cloned it into. You need a [Meko](https://github.com/yugabyte/meko) key and a datapack (a Meko workspace; a team shares one), as environment variables or in `~/.config/meko/meko.env` ([`.env.example`](.env.example) lists them):

```sh
shrug run -- pytest tests         # every agent and every person, instead of plain pytest. Works without Meko too
shrug pool                        # after some dozens of runs: what do the failing ones have in common? It names a suspect, says that they fail when they run late, or says "not enough"
shrug prove                       # 20 runs with the suspect, 20 without, then the shortest command (95 runs on our case)
shrug approve 1 --because "…"     # a person says yes. From then on an agent that meets it is told, if Meko answers in time
shrug check 1 --test <the test>   # the next agent makes sure that it is the same cause
shrug recheck 1                   # later: does it still hold? If not, a person runs shrug retire 1
```

For your agents: [`integrations/`](integrations/README.md), with the rule text and the list of what they may call.

A cause can go out of date. `recheck` replays it: on the commit it was proven on, 20 of 20 against 0 of 20; on the same commit with [our fix](evidence/p2a/logs/recheck.log), 0 of 20 against 0 of 20, "It no longer holds". A person then withdraws it. [A weekly job](.github/workflows/proofs.yml) runs the same check on the project's newest version, without a key; it hasn't run on GitHub yet.

If Shrug isn't installed in that environment, the tests run as usual and Shrug says that there is no card.

## What leaves your machine

A card holds which tests ran in which order and how each ended, pytest's exit code, the versions of Python and its packages, commit and branch, and a few conditions such as time zone and number of workers. It holds no file contents. A test that was interrupted, or never started, is not on it. With a plugin that retries failed tests, the first attempt counts.

With Meko on, these go there too: the names of the project, the tool and the agent, your test command, the sentence in which the agent waves the failure away, its private guess if it makes one, and the line in which it says which memory it used. When Shrug asks about a failure: the error type and first line, the test's name and file, and on a second try the files that ran before it; or the start of the log you give to `shrug ask`. Its answers and the verdicts of `check` and `excuse`, with test names, go there too. When you prove a cause, its case file (test names, commands, counts, error lines), already before you approve it; and after that the text you approve. Before anything is sent, Shrug masks home folders, e-mail addresses, logins inside addresses, keys in [the formats it knows](src/shrug/scrub.py), and the values of environment variables whose name contains key, token, secret, pass or credential (6 characters or more). It does not recognise other secrets.

## Tests

208 Python tests: 200 pass on Python 3.10, 3.12 and 3.14, and the 8 that need a database pass on YugabyteDB. Most of the flow runs against a stand-in for Meko ([`tests/fake_meko.py`](tests/fake_meko.py)); what ran on the real Meko Cloud is in [`evidence/p1b/`](evidence/p1b/README.md) and [`evidence/p2a/`](evidence/p2a/README.md). Last full run: [`tests.log`](evidence/p1c/tests.log).

```bash
uv run pytest                            # the database tests are skipped without SHRUG_TEST_DB
bash scripts/ci_local.sh                 # the same steps as CI, in containers
```

Apache-2.0.
