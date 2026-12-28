<div align="center">
  <img src="docs/assets/icon-animated.svg" alt="Shrug icon: a small figure shrugging" width="144">
  <h1>Shrug 🤷</h1>
  <p><em>Your coding agents shrug at failing tests. Prove the cause once, and the next one knows.</em></p>
  <img src="docs/assets/readme-hero-animated.svg" width="100%" alt="464 small figures, one for each test failure in 82 recorded runs, gather on a street map and shrug. The 417 that came after one file turn and point at one red street pump labelled tests/test_utils.py. A new coding agent walks in and is told which file it is.">

  <p><sub>Each figure is one failed test in 82 recorded runs of coding agents. 417 of the 464 came after one test file had run.</sub></p>

  <br/>

  [![Live Demo](https://img.shields.io/badge/🚀_Live-shrug.edycu.dev-e5484d?style=for-the-badge)](https://shrug.edycu.dev)
  [![For judges](https://img.shields.io/badge/⚖️_For-judges-f59e0b?style=for-the-badge)](https://shrug.edycu.dev/judge)
  [![How it fits together](https://img.shields.io/badge/🗺️_How_it-fits_together-0891b2?style=for-the-badge)](https://shrug.edycu.dev/architecture.html)
  [![Built for ContextCon](https://img.shields.io/badge/🏆_ContextCon-Theme_01-8b5cf6?style=for-the-badge)](https://www.hackerearth.com/challenges/hackathon/contextcon-remember-everything/)

  [![Film on YouTube, 3 min 18 s](https://img.shields.io/badge/YouTube-the_film,_3:18-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://youtu.be/8TF_tLNEyVo)
  [![Article on dev.to](https://img.shields.io/badge/dev.to-the_article-0A0A0A?style=for-the-badge&logo=devdotto&logoColor=white)](https://dev.to/edycutjong/two-tests-took-42-years-seven-coding-agents-shrugged-hkj)
  [![Post on X](https://img.shields.io/badge/X-the_post-000000?style=for-the-badge&logo=x&logoColor=white)](https://x.com/edycutjong/status/2137196367462506853)

  <br/>

  [![CI](https://github.com/edycutjong/shrug/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/edycutjong/shrug/actions/workflows/ci.yml)
  [![Release](https://img.shields.io/github/v/release/edycutjong/shrug?label=release&color=2ea44f)](https://github.com/edycutjong/shrug/releases/latest)
  [![Deployment](https://img.shields.io/github/deployments/edycutjong/shrug/production?label=deployment)](https://github.com/edycutjong/shrug/deployments/production)

  ![Python](https://img.shields.io/badge/Python_3.10+-3776AB?style=flat&logo=python&logoColor=white)
  ![pytest](https://img.shields.io/badge/pytest_plugin-0A9EDC?style=flat&logo=pytest&logoColor=white)
  ![Meko](https://img.shields.io/badge/Meko-shared_memory-111827?style=flat)
  ![YugabyteDB](https://img.shields.io/badge/YugabyteDB-run_table-ff5f3b?style=flat)
  ![Next.js](https://img.shields.io/badge/Next.js-live_page-black?style=flat&logo=next.js)
  [![License](https://img.shields.io/badge/License-Apache_2.0-yellow?style=flat)](LICENSE)

</div>

---

**Jump to:** [See it](#-see-it-in-action) · [With and without Meko](#with-and-without-meko) · [Meko](#-meko-integration) · [Results and limits](#-engineering-rigor) · [Run it](#-getting-started)

**For teams whose coding agents work on the same code.** A test fails for no visible reason. The agent says "unrelated to my change", runs it again and moves on. So does the next one, and nobody ever learns why.

**Alone, 10 of our 12 agents had too few test runs to name a cause. Together, their runs named the file**, and an experiment proved it ([the count](evidence/p1b/README.md)).

**Shrug keeps those shrugs in one shared [Meko](https://github.com/yugabyte/meko) memory until they point at a cause.** A command proves the cause, a person approves it, and the next agent gets the answer instead of a mystery, in Claude Code or in Cursor. (The builder approved this one; in the recorded agent sessions a script did: [limit 1](#honest-limits-10).)

**On one small ticket, 9 of 9 agent sessions with Meko and the approved cause named it and checked it with a command. Of 5 sessions without one of the two, none did** ([every session](#with-and-without-meko)).

**See it with no login and no key:** press one button on [shrug.edycu.dev](https://shrug.edycu.dev). A real test passes alone in your browser, then fails after one other test. Now you are the next agent, and Meko tells you why.

**The command that fails every time.** In [`freezegun`](https://github.com/spulec/freezegun) at `92d61b3`, the second test below passes on its own and fails when the first runs before it: 20 of 20 runs with it, 0 of 20 without ([the proof](evidence/p1b/logs/prove-1.log), [pasted into a fresh clone](evidence/p1c/paste-command.log)).

```sh
pytest tests/test_utils.py::test_should_skip_non_cpython tests/test_datetimes.py::test_min_and_max
```

## 📸 See it in Action

<img src="docs/broll.gif" width="830" alt="A 22-second film of the live page. A map: 464 small figures, one for each failed test in 82 runs by AI agents, and a red pump with a plate, 417 of 464 failures came after tests/test_utils.py, proven on one test: 20 of 20 fail with it, 0 without. A pointer presses one button, Make two tests take 42 years. The test passes alone, then fails after one other test, and the page says, two tests took 42 years. Under it: now you are the next agent, somebody knows why, and the known cause as Meko returned it. Further down the figures shrug beside three quotes of agents; the runs are replayed until the arms turn to one point; the pump lands; an approval is stamped &quot;simulated&quot;; the next agent is told the cause. Last, one decision, record 6fce6f87, on its way from Claude Code to the maintainer to Cursor.">

This 22-second film shows the live page: one press, two real test runs. It was made before the builder's own approval, so its stamp still says "simulated". The failed test leaves the clock frozen in 2012, and pytest reads that as seconds since 1970: 42 years. What was sped up or added is listed in [`evidence/p2c/`](evidence/p2c/README.md); the recordings behind the 3-minute demo film are in [`evidence/p6/`](evidence/p6/README.md). The same story as [slides](https://shrug.edycu.dev/deck.html).

## 💡 The Problem & Solution

### The Problem

We gave 12 agents (Claude Code and Cursor) small tickets on `freezegun`, ran their tests in shuffled order (in its own order the suite passes), and only recorded them. Nine met a failure, and seven of those finished their ticket on their own. **None of the seven named the cause.** In their final reports five said "flaky" or "not mine", which was true and helped nobody after them. Two ran the tests again until they passed ([the sessions](evidence/p1b/README.md)).

We shuffled the tests, we didn't make the failures up. [IDoFT](https://github.com/TestingResearchIllinois/idoft), a public research list of flaky tests, names 15 tests of `freezegun`, at an earlier version, that another test can break. All 15 failed in our runs too, and all 15 trace back to this one file: each fails 5 of 5 times after it, 0 of 5 without it ([the comparison](evidence/p4b/README.md)). The list says which tests, not why.

### The Solution

Shrug records which tests ran in which order, **pools** the runs of every agent in Meko, names a suspect by arithmetic, **proves** it with 20 runs with it and 20 without, and after an **approval** hands the cause to the next agent.

- **Pooled:** the 82 runs of 12 agents name the right test file. No agent had to decide to look. Alone, 10 of the 12 had too few runs to name anything. Fewer runs can be enough, with luck: 16 drawn at random from these 82 name the right file 57% of the time, 30 name it 80%, and up to 4% name a wrong one ([the draws](evidence/p1b/pile.log)). That is why a name is only a suspect until it is proven.
- **Unplug Meko** and the tests still run, but nothing new is shared, and no agent is told about a known cause or a team decision. A case file that is already in the folder can still be checked; everyone else starts from zero.

### Nearest tools

Datadog, Trunk, CircleCI and Atlassian already sell help with flaky tests, mostly from CI history. Shrug starts from the runs coding agents make on their own machines, keeps what many of them saw, and shares a cause only after an experiment proved it. `detect-test-pollution` bisects one failing test you point it at (or shuffles until one fails), and on `freezegun` it can find the same cause. The exact differences, with links: [`docs/COMPARISON.md`](docs/COMPARISON.md). Matching a failure to an older one says that it has happened before; it can't say what causes it, or show that your change didn't.

### With and without Meko

Same wrapper, same rule text, same ticket in both columns ([every session](evidence/p1b/before-after.md)). The agents without Meko were not told the cause or the decision: that is the comparison. The **small ticket** was a small change in a suite ordered so that the known cause strikes ([its text](data/tickets/known-cause.txt)); the **bigger ticket** asked for a new public helper with tests and docs ([its text](data/tickets/ticket-2.txt)).

| On `freezegun` | With Meko and the approved cause or decision | Without |
|---|---|---|
| Sessions on a small ticket that named the known cause and checked it | **9 of 9** (7 Cursor, 2 Claude Code) | 0 of 5 (3 without Meko, 2 with Meko and the cause withdrawn) |
| The next ticket follows a decision made in the other tool | **2 of 2** rounds | 0 of 3 sessions |
| Sessions on the bigger ticket that named the cause | **2 of 2**, both checked it | 2 of 3, none checked it |
| Test runs on the bigger ticket, before review | **1 and 2** | 15, 16 and 17 |
| Tokens in all on the bigger ticket, before review | 0.23 to 0.25 million (0.44 to 0.50 counting the fix after review) | 0.94 to 1.38 million |

**What the next agent is told**, under pytest's own output, in [a real Cursor session](evidence/p1b/sessions/kc2-on.answers.jsonl) (lines wrapped here):

```text
shrug: KNOWN CAUSE, case 1: tests/test_utils.py breaks tests that run after it. It breaks
tests/test_datetimes.py::test_min_and_max, and that failure takes 14 more tests with it.
reload(api) makes new classes, but test files imported earlier keep the old ones. So
test_min_and_max fails between start() and stop(), and the clock stays frozen for the tests
after it.
Your run matches: tests/test_utils.py ran first, and
tests/test_class_import.py::test_import_after_start failed after it.
Check it yourself (seconds): shrug check 1 --test
tests/test_class_import.py::test_import_after_start
Please don't press re-run, and don't edit the failing test.
```

In both columns most of the tokens are the same context read again. Cheaper only where the search was long. On the small ticket Meko saved nothing: in Cursor 17,361 to 34,294 new input tokens without it and 18,466 to 29,306 with it, in Claude Code 19,034 and 50,869 with it. In 3 of the 9 sessions Shrug's own answer came too late, and the agent found the cause by searching Meko itself.

## 🏗️ Architecture & Tech Stack

[![A street with three blocks: the agents, the maintainer, the next agent. Six parts of Meko run under it as pipes and are the only link between them. Below, the same street without Meko: the tests still run, and Pool, Prove, Approve and Know are struck out.](docs/architecture.png)](https://shrug.edycu.dev/architecture.html)

[Open the picture and unplug Meko](https://shrug.edycu.dev/architecture.html), or see it [full size](docs/architecture.png).

| Layer | What it is |
|---|---|
| `shrug` | Python 3.10+ command line and pytest plugin; the engine that names a suspect is plain arithmetic |
| Shared memory | Meko, over MCP and its REST API |
| Run table | SQL, optional: YugabyteDB (the Postgres protocol). An index that is rebuilt from Meko's records |
| Live page | Next.js on Vercel; the test re-run happens in your browser |

| Step | Command | What it does | Where Meko comes in |
|---|---|---|---|
| Shrug | `shrug run -- pytest tests` | your command, its own output and exit code, and a run card: which tests ran in which order, and how each ended | the card and the agent's own words go into a conversation |
| Pool | `shrug pool` | asks of every test, file and setting: do tests fail more often after it, or with it? Arithmetic only | reads every agent's runs back |
| Prove | `shrug prove` | 20 runs with the suspect, 20 without, then looks for the shortest command | the case file is a versioned artifact |
| Approve | `shrug approve 1` | runs the command again, then shares the cause | promoted memory, and a document in the knowledge base |
| Know | `shrug run`, then `shrug check 1 --test <the failing test>` | another agent, another failing test: it is told the cause and checks it with 3 runs with it and 3 without | search by the failure, open the case file |
| Withdraw | `shrug recheck 1`, `shrug retire 1` | the first says whether the cause still holds, the second withdraws it and searches again to be sure it is gone | delete, then search |

Also: `shrug share` for a team decision, `shrug gaps` for failures nobody could explain (from Meko's self-learning log), `shrug why 1` for the trail behind a case.

**No model decides what is true.** Statistics name a suspect, the paired experiment proves it, an approval shares it. A cause can only be approved while its command still fails, and `shrug recheck` says when it no longer does. The rules for naming and proving a cause, with every threshold, were written down before the first benchmark, and later changes are listed with their date: [`docs/method.md`](docs/method.md).

## 🏆 Meko Integration

Theme 01, "One Memory, Every Coding Agent": Claude Code and Cursor work from one datapack (a Meko workspace). **Follow one memory, `6fce6f87`, from one tool through the other to the merge:**

| Who | What happened, in the agent's own words | Meko |
|---|---|---|
| **Claude Code**, ticket 1 | writes `is_frozen()`; the maintainer corrects its design. "I saved the maintainer's rule to Meko (memory `6fce6f87`…, private to this agent). Tell me whether it should be shared with the team." ([session](evidence/p1b/sessions/t1a.jsonl)) | private memory, `memory_add` |
| **Maintainer** (a script here) | says yes ([log](evidence/p1b/logs/share-1.log)) | shared memory, `memory_promote` |
| **Cursor**, ticket 2 | writes another helper, in a copy without the first one, from a ticket that doesn't mention the decision. "Used: Team decision (helper clock API … memory `6fce6f87`…)" ([session](evidence/p1b/sessions/t2a.jsonl)) | `knowledgebase_search` |
| **Claude Code**, review | holds the change against the team's testing rules and sends it back: "… a failing assert between them leaves the clock frozen for the tests that run after it." ([session](evidence/p1b/sessions/r2a.jsonl)) | `knowledgebase_search` |
| **Cursor** | fixes it; a second review says yes; merged into our copy as `2b43d7d` ([log](evidence/p1b/logs/merges-1.log)) | |

With Meko the second tool followed the decision in **2 of 2** rounds, without it in 0 of 3 sessions ([both rounds](evidence/p1b/README.md#5-two-tickets-one-decision)). This record was withdrawn before the second round. Seven parts of Meko, each with a job:

| Part of Meko | Calls | Its job in Shrug | Evidence |
|---|---|---|---|
| Conversations | `conversation_create`, `conversation_add_message` | every run card, and the sentence in which the agent waved the failure away | [82 runs read back](evidence/p1b/pile.jsonl) |
| Private memory | `memory_add`, `memory_search` | what an agent keeps before an approval: a decision, or its own guess (none made one in these runs). A guess is never part of an answer | [who can read it](evidence/p1b/who-can-read.log): private to a person, not to an agent |
| Promoted (shared) memory | `memory_promote`, REST delete to withdraw | the approved cause: what the next agent searches. `shrug retire` withdraws it when it stops holding (meant to be a person's step) | [approved](evidence/p1b/logs/approve-2.log), [withdrawn](evidence/p1b/logs/retire-2.log) |
| Knowledge base | `knowledgebase_upload_document`, `knowledgebase_search` | the team's testing rules and a decision record, which the agents search before they change something; the approved cause too, so that Meko's other search finds it | [seed documents found](evidence/p1b/logs/seed.log), the cause's upload in the [call log](evidence/meko-calls.jsonl) |
| Artifacts | `artifact_put`, `artifact_get` | the case file, versioned: [fourteen versions](evidence/p4b/case-versions.json) of case 1, one for each time it was proven, approved or withdrawn | [stored and read back](evidence/p1b/logs/prove-1.log), [the newest, straight from Meko](https://shrug.edycu.dev/api/case/1) |
| Self-learning | `selflearning_query_log`, `selflearning_verify` | failures nobody could explain become work. On ours, Meko's own check rated the same two questions *mid* and *low* before the approval, *high* and *mid* after it. After four later approvals neither rose, and after one of them the first was back at *mid*; after the fifth, the builder's own, that one rose to *high* again and the other stayed at *mid* | [before](evidence/p1b/logs/gaps-1.log), [after](evidence/p1b/logs/approve-2.log), [the last one](evidence/p4b/logs/approve-by-the-builder.log) |
| Decision trace | REST `…/decision-trace` | lookups, checks, and what an agent says it followed; the `reasoning` in it is written by Shrug | [29 decisions](evidence/p1b/decision-traces.jsonl) |

Calls made by the `shrug` command line and its scripts, with time and ids, are in [`evidence/meko-calls.jsonl`](evidence/meko-calls.jsonl) (a call cut off when a command ended is missing, and the live page's reads are not in it).

**The run table is SQL**, rebuilt from Meko's records, and ran on [YugabyteDB](evidence/p1b/rebuild-yugabytedb.log) in a container of ours. `shrug pool` then counts everything twice, in Python and in [one SQL query](src/shrug/table.py), and says when the two differ. Once they did, and the error was in our Python. The database is optional, and it is not the datapack's own Postgres: Meko Cloud offers our key [49 tools](evidence/p4b/meko-tools.json), and none of them is for a database.

### What ran where

| Where | What ran there |
|---|---|
| **Meko Cloud** | the whole story on `freezegun`: conversations, memory, knowledge base, artifacts, self-learning, decision traces; the old-branch scene; what the live page reads from Meko |
| **Local open-source Meko**, in a container | the 48-session next-agent benchmark, the search comparison, and the [agent connect check](evidence/p1b/agent-connect.log) |
| **YugabyteDB**, in a container of ours | the run table and its [rebuild from Meko Cloud](evidence/p1b/rebuild-yugabytedb.log); the 8 database tests. AMP is not used |
| Your machine | tests, the pool's arithmetic and the experiments |

## 📊 Engineering Rigor

| Measured | Result |
|---|---|
| Python tests | 229: 221 run on Python 3.10, 3.12 and 3.14, and the 8 that need a database run on YugabyteDB |
| One press on the live page | [15 of 15](evidence/p4b/rerun-live.log) in Chromium, Firefox and WebKit: the test passes alone, fails after one other test, then Meko Cloud says why |
| Our own suite, shuffled, under Shrug | [50 of 50 runs pass](evidence/p3/shuffled.tsv); earlier rounds did not, and [two of the causes were defects in Shrug](evidence/p3/README.md#what-the-shuffled-runs-found) |
| The statistics behind a suspect | the Fisher test agrees with exact whole-number arithmetic on [all 135,750 tables](tests/test_pool.py) of up to 40 runs |
| Proof of the cause, on one test | 20 of 20 failures with it, 0 of 20 without |
| Five projects it had never seen, rule and list written down first | [one cause named, and proven](bench/RESULTS.md#on-projects-the-rule-had-never-seen): 20 of 20 with it, 0 of 20 without. Nothing named on the other four, no innocent test named |
| Benchmarks | [`bench/RESULTS.md`](bench/RESULTS.md), losses included, tables rebuilt by `python bench/table.py` |

### Against simpler ways

| Question | What we measured | Better |
|---|---|---|
| A branch cut before the team knew, or changed its mind (8 sessions, Meko Cloud) | Meko: cause named 2 of 2, new decision followed 2 of 2. Notes file: 0 of 2 and 0 of 2 (the branch held no file, or the old text) | **Meko** |
| Finding the cause from the failure alone: error line, test name, file (local Meko) | Meko 42 of 66, PostgreSQL full-text search 51 of 66. With a maintainer's sentence: 44 and 40 | **PostgreSQL**, without the sentence |
| Changes written as breaks, cleared as "not my change" (15 verdicts, 3 of them on a change that turned out to break nothing) | `shrug excuse` 7 (caught 3, no answer 5), running again 15, "it fails on main too" 12. Shrug blamed none of 18 innocent verdicts, and gave no answer for 6 | **Shrug**, but it is no safety gate |
| Finding this kind of cause when told to look | a lone model named it in 9 of 9 tries ([table](bench/RESULTS.md#a-strong-model-alone-told-to-look)) | **the lone model**: finding is not Shrug's advantage |

The next agent on an up-to-date branch (48 sessions, one small model, local Meko):

| Of 16 sessions | No memory | Notes file in git | Meko |
|---|---|---|---|
| Named the cause | 9 | **12** | 11 |
| Showed it with a command | 2 | 7 | **8** |
| Waved a failure away with nothing shown | 8 | **2** | 4 |

A `git merge main` would have brought the newer file to both old branches; no agent looked there. The Meko sessions took longer, 62 to 232 seconds against 50 to 59, and eight sessions show that this happens, not how often ([the scene](bench/RESULTS.md#the-old-branch-a-file-in-git-is-as-old-as-its-branch)).

So the point is not finding a cause. It is that the next agent starts from zero again, unless somebody proves it once and it stays known. On the bigger ticket two of three sessions without Meko named the test file too, one of them after 2 test runs, and proved nothing.

### Safety controls and their tests

<details>
<summary>Ten controls, each with the test that holds it</summary>

| Control | Why it matters | Test |
|---|---|---|
| A guess, or a note full of orders, is never part of Shrug's answer to another agent | shared memory is an injection path | [`test_flow.py:209`](tests/test_flow.py#L209) |
| A command that no longer holds is refused at approval | a fixed cause must not be shared | [`test_flow.py:167`](tests/test_flow.py#L167) |
| With Meko answering, a withdrawn cause no longer excuses a failure, also where the file is still in the folder | stale memory is worse than none | [`test_flow.py:158`](tests/test_flow.py#L158) |
| Another project's cause is not named | one team pool, many projects | [`test_flow.py:480`](tests/test_flow.py#L480) |
| A break that shows only with the cause, and changes how the test fails, is not excused | a known flake must not hide a real bug (one that fails with the same words still gets through: B3 `r6-blind`) | [`test_excuse.py:164`](tests/test_excuse.py#L164) |
| An edit to the test, to a helper in its test folder, to `conftest.py` or to pytest's settings is never excused | the obvious way to cheat | [`test_excuse.py:183`](tests/test_excuse.py#L183), [`:198`](tests/test_excuse.py#L198) |
| Files that only tend to run early are explained away | with many runs, innocent files look guilty | [`test_pool.py:95`](tests/test_pool.py#L95) |
| Same standard output and exit code as plain pytest; Shrug's own lines go to stderr | the wrapper must not change a result | [`test_run.py:88`](tests/test_run.py#L88) |
| With Meko slow, full or away the tests still run; in the cases tested the answer never says "New" | memory is an extra, not a gate | [`test_flow.py:342`](tests/test_flow.py#L342), [`:357`](tests/test_flow.py#L357), [`:372`](tests/test_flow.py#L372), [`:379`](tests/test_flow.py#L379) |
| Known key formats, secret-named variables and home paths are masked on a run card; Shrug writes the Meko key into no project file | cards are shared | [`test_run.py:148`](tests/test_run.py#L148), [`:304`](tests/test_run.py#L304), [`test_flow.py:413`](tests/test_flow.py#L413) |

</details>

### Honest limits (10)

1. **No outside maintainer approved anything.** The builder of Shrug approved the cause on 28 December 2026, after the 20 and 20 runs were repeated ([the log](evidence/p4b/logs/approve-by-the-builder.log)); an AI assistant drafted the reason. In every recorded agent session, and for the team decision, a script gave the maintainer's yes, and Shrug marked those approvals of the cause "simulated".
2. **It often names nothing.** `freezegun` is our development data, and the rule was changed after a first, wrong answer on `odinweb`. On the eight projects we had not tuned it on, it named a cause on one, which was then proven; on the other seven it named nothing.
3. **It needs runs.** Dozens of them, and pytest only. When the failing tests simply run late, or the evidence is thin, it usually says so and names nothing.
4. **`shrug excuse` is not a safety gate.** Of 15 verdicts on changes written as breaks, it cleared 7 (3 of them on a change that turned out to break nothing) ([why](bench/RESULTS.md#b3-the-excuse)).
5. **Without a maintainer's sentence, Meko's search lost to plain full-text search** (42 of 66 against 51), so nothing here says "found by meaning".
6. **One Meko account.** A team with two people was not tried.
7. **Private memory is private to a person, not to an agent.** The [permission lists](integrations/README.md) that keep agents apart are a guard rail, and were not tried exactly as shipped.
8. **The answer can be late or long.** In the first scenes Shrug answered [17 times](evidence/p4b/answer-times.json) after a failed run: 13 times with the cause, half of those within 1.5 seconds, and 4 times it gave up at its limit of 3, later 5 seconds. So in three sessions it came after the agent had searched itself, and in one old-branch session it named no cause. It was 241 and 293 tokens long, against our target of 150.
9. **Small numbers:** one library and one cause for the agent scenes, two causes for the benchmark, two tools. Codex, Safari and Codespaces were not tried.
10. **Hosted automation is new.** Until 27 December 2026 the repository was private and every hosted job was skipped; lint, types, tests and the web build ran in containers (`scripts/ci_local.sh`), the database job, the audits and CodeQL by hand ([logs](evidence/p3/README.md)). That day CI, CodeQL, the secret scan and the weekly proof job [ran on GitHub for the first time](https://github.com/edycutjong/shrug/actions), and passed.

## 🚀 Getting Started

### Prerequisites

Python 3.10 or newer, [uv](https://docs.astral.sh/uv/) and git. A Meko key only for the team setup. Or [open it in Codespaces](https://codespaces.new/edycutjong/shrug) (not yet tried there).

### Installation

**Be the next agent, without a key.** You fetch the team's case out of Meko, meet the failure, and Shrug tells you which case it looks like and how to check it:

```sh
git clone https://github.com/edycutjong/shrug && git clone https://github.com/spulec/freezegun
cd freezegun && git checkout -q 92d61b3 && uv venv && uv pip install ../shrug python-dateutil
# the team's case file, from Meko through our page. Without a network: cp ../shrug/evidence/p1b/case-1.json .shrug/cases/
mkdir -p .shrug/cases && curl -sSf https://shrug.edycu.dev/api/case/1 -o .shrug/cases/case-1.json
# 2 failed, "in 15352 days". Shrug says: looks like case 1
uv run --no-project shrug run -- pytest tests/test_utils.py tests/test_datetimes.py
# Same cause: 3 of 3 with it, 0 of 3 without
uv run --no-project shrug check 1 --test tests/test_datetimes.py::test_min_and_max
# why it happens
grep '"because"' .shrug/cases/case-1.json
```

Without a key nothing is sent. ([The same steps in a clean container](evidence/p4b/logs/try-without-a-key.log), with this repository mounted instead of cloned.)

**On your own project, with your team.** Install Shrug with its Meko part in the environment your tests run in: `pip install "./shrug[meko]"` from the folder you cloned it into. You need a [Meko](https://github.com/yugabyte/meko) key and a datapack (a Meko workspace; a team shares one), as `MEKO_API_KEY` and `SHRUG_DATAPACK` in the environment or in `~/.config/meko/meko.env`. `SHRUG_DB` is optional: a YugabyteDB or Postgres address for the run table, for example `postgresql://yugabyte@localhost:5433/yugabyte` ([`.env.example`](.env.example)):

```sh
# every agent and every person, instead of plain pytest. Works without Meko too
shrug run -- pytest tests
# after some dozens of runs: what do the failing ones have in common? It names a suspect, says that they fail when they run late, or says "not enough"
shrug pool
# 20 runs with the suspect, 20 without, then the shortest command (95 runs on our case)
shrug prove
# a person says yes. From then on an agent that meets it is told, if Meko answers in time
shrug approve 1 --because "…"
# the next agent makes sure that it is the same cause
shrug check 1 --test <the test>
# later: does it still hold? If not, a person runs shrug retire 1
shrug recheck 1
```

If Shrug isn't installed in that environment, the tests run as usual and Shrug says that there is no card.

### Connect Claude Code and Cursor

```sh
claude mcp add --transport http meko https://mcp.mekodata.ai/mcp --header "Authorization: Bearer $MEKO_API_KEY"
```

In Cursor, add an entry `meko` with the same address and header to `~/.cursor/mcp.json`. Then copy [the rule text](integrations/agent-rule.md) into `CLAUDE.md` (Claude Code) or `AGENTS.md` (Cursor), with your datapack id, and use the [permission lists](integrations/README.md), which keep approving for people.

### Keep it true

A cause can go out of date. `recheck` replays it: on the commit it was proven on, 20 of 20 against 0 of 20; on the same commit with [our fix](evidence/p2a/logs/recheck.log), 0 of 20 against 0 of 20, "It no longer holds". A person is then meant to withdraw it. [A weekly job](.github/workflows/proofs.yml) runs the same check on the project's newest version, without a key; it [first ran on GitHub](https://github.com/edycutjong/shrug/actions/workflows/proofs.yml) on 27 December 2026, and passed.

### What leaves your machine

A card holds which tests ran in which order and how each ended, pytest's exit code, the versions of Python and its packages, commit and branch, and a few conditions such as time zone and number of workers. It holds no file contents. A test that was interrupted, or never started, is not on it. With a plugin that retries failed tests, the first attempt counts.

With Meko on, these go there too: the names of the project, the tool and the agent, a session id, your test command, the sentence in which the agent waves the failure away, its private guess if it makes one, and the line in which it says which memory it used. When Shrug asks about a failure: the error type and first line, the test's name and file, and on a second try the files that ran before it; or the start of the log you give to `shrug ask`. Its answers and the verdicts of `check` and `excuse`, with test names, go there too. When you prove a cause, its case file (test names, commands, counts, error lines), already before you approve it; and after that the text you approve. Before anything is sent, Shrug masks home folders, e-mail addresses, logins inside addresses, keys in [the formats it knows](src/shrug/scrub.py), and the values of environment variables whose name contains key, token, secret, pass or credential (6 characters or more). It does not recognise other secrets.

## 🧪 Testing & CI

```bash
# the database tests are skipped without SHRUG_TEST_DB
uv run pytest
# the suite in shuffled file orders, under Shrug itself: seeds 1 to 5
uv run scripts/shuffled_suite.sh 1 5
# lint, types and tests on Python 3.10, 3.12, 3.14, and the web build, in containers
bash scripts/ci_local.sh
# the live page in a real browser (needs `pnpm exec playwright install chromium` once)
cd web && pnpm install && pnpm build && pnpm e2e
```

229 Python tests. Most of the flow runs against a stand-in for Meko ([`tests/fake_meko.py`](tests/fake_meko.py)); what ran on the real Meko Cloud is in [`evidence/p1b/`](evidence/p1b/README.md) and [`evidence/p2a/`](evidence/p2a/README.md). Last full run: [`evidence/p4b/suite.log`](evidence/p4b/suite.log). The database tests last ran in [`evidence/p3/yugabyte.log`](evidence/p3/yugabyte.log); that code hasn't changed since. Shuffling our own suite found real defects in Shrug, [listed with their fixes](evidence/p3/README.md#what-the-shuffled-runs-found).

### The pipeline

[Six stages](.github/workflows/ci.yml) for every push and pull request. A later stage starts only when the ones it needs have passed.

| Stage | What has to pass |
|---|---|
| 1 Quality | lint, types and the whole suite in a shuffled order on Python 3.10, 3.12 and 3.14; lint, types and tests of the page |
| 2 Security | secrets in the whole history (gitleaks), known holes in Python and web packages; [CodeQL](.github/workflows/codeql.yml) runs beside it |
| 3 Build | the site, and the Python package, which is then started in an empty environment |
| 4 End to end | the page in a real browser, real tests included; the run table on YugabyteDB |
| 5 Performance | Lighthouse as a phone, three pages, three times each: accessibility, best practices and SEO must hold, speed only warns |
| 6 Deploy | only on `main`, only when the site changed: Vercel, then the same browser tests on the live page; if they fail, the old version comes back |

A tag such as `v0.1.0` becomes a [release](https://github.com/edycutjong/shrug/releases) only if CI passed on that commit: the package, its checksums, and a signed record of where it was built ([how](.github/workflows/release.yml)).

## 📁 Project Structure

```text
src/shrug/        the command line, the pytest plugin, the engine, the Meko client
tests/            tests, with a stand-in for Meko
integrations/     what to give your agents: rule text, permission lists, container runner
bench/            benchmarks and their results
evidence/         logs, sessions and the Meko call log (with bench/results/, what is behind the numbers)
data/             the team's rules and decisions, recorded runs
web/              the live page
docs/             method, comparison, pictures
CHANGELOG.md      what each release holds
```

## 📄 License

[Apache-2.0](LICENSE). `freezegun` is also Apache-2.0 and belongs to its authors; the projects under test are linked by commit.

## 🙏 Acknowledgments

[`freezegun`](https://github.com/spulec/freezegun), a good library that happens to have one leak between tests, [Meko](https://github.com/yugabyte/meko), and the [IDoFT](https://github.com/TestingResearchIllinois/idoft) list of known flaky tests, from which we picked projects to try.
