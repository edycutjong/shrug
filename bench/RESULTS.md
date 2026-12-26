# Benchmarks

Built by `python bench/table.py` from the files beside it. The method and its thresholds were fixed before the first run: [`docs/method.md`](../docs/method.md), with every later change labelled there.

## B1. What could be proven

| Case | Tests that failed in 60 runs | First rule, pool of 60 | Rule as it is now, pool of 60 | Proven cause (the answer key) | Nominated by | Experiment runs |
|---|---|---|---|---|---|---|
| freezegun (rule developed on it) | 22 | `test_utils.py`: proven (20 of 20 with it, 0 of 20 without) | suspect | `test_utils.py` | the pool | 88 |
| crom | 36 | late | late | `test_model.py::TestAutoIdentifiers::test_bad_autoid`, `test_multiple_instantiation.py::TestMIClasses::test_destruction` | shortening script | 168 |
| config-better | 12 | late | late | none | nobody | 40 |
| odinweb (rule changed on it) | 14 | `test_containers.py::TestApiContainer::test_extra_option`: not proven (20 of 20 with it, 20 of 20 without) | suspect | `test_swagger.py::TestSwaggerSpec::test_get_swagger` | the pool | 104 |
| accessify | 12 | not enough | not enough | none | nobody | 0 |

On these five the pool names a proven cause on 2, and neither was new to it: the rule was developed on `freezegun` and changed after its first answer on `odinweb`, which was an innocent test. On the other three it named nothing, even with all 60 runs. Projects it had never seen are in the next table. The change is described in [`docs/method.md`](../docs/method.md), the first results are kept in [`results/b1-prove-first-rule/`](results/b1-prove-first-rule).

## On projects the rule had never seen

| Project | Tests | Fail now and then | Runs with such a failure | The pool says | The experiment says |
|---|---|---|---|---|---|
| [cloudnetpy](https://github.com/tukiains/cloudnetpy) at `26f2607` | 439 | 29 | 60 of 60 | "Not enough yet", no suspect | - |
| [easypy](https://github.com/weka-io/easypy) at `9501c3e` | 212 | 43 | 60 of 60 | "It fails when it runs late", no suspect | - |
| [pykicad](https://github.com/dvc94ch/pykicad) at `cdebcae` | 48 | 28 | 51 of 60 | "It fails when it runs late", no suspect | - |
| [flask-multi-redis](https://github.com/max-k/flask-multi-redis) at `fa781d3` | 33 | 26 | 20 of 60 | a suspect | `test/unit/test_flask_multi_redis.py::test_redis_import_error`: **20 of 20 with it, 0 of 20 without** |
| [domain2idna](https://github.com/PyFunceble/domain2idna) at `39a1c4e` | 15 | 12 | 60 of 60 | "It fails when it runs late", no suspect | - |

**A proven cause on 1 of 5, and no innocent test named.** The rule, the list of projects and what counts were written down and committed before the first run ([`docs/method.md`](../docs/method.md)), and the rule had been frozen before that. 60 shuffled runs each, made by a script and not by coding agents. Tried and not usable: `mythx-cli` (its tests did not run in our setup: the timeout plugin we add does not load there); `saga` (it does not install).

The cause in `flask-multi-redis`: [one test pretends that Redis isn't installed](https://github.com/max-k/flask-multi-redis/blob/fa781d3598448a6429309a686de9a8adb53f9f34/test/unit/test_flask_multi_redis.py#L10-L20) and does not put it back, so tests that need Redis fail after it. The command names the pair; the reason is what we read in the code.

## B1. Piles of runs: how often the right cause is named

Each cell is **right / wrong**, in percent, of 900 piles drawn without replacement from the case's 60 recorded runs (seeds 1, 2, 3). The rest named nothing. One agent that pays for n runs itself has the same numbers as a pool of n.

| Case | Arm | 3 runs (one agent, Meko off) | 8 | 12 | 14 | 16 | 20 | 30 |
|---|---|---|---|---|---|---|---|---|
| freezegun (rule developed on it) | **pool, by cause (Shrug)** | 0 / 0 | 5 / 1 | 58 / 2 | 81 / 1 | 95 / 0 | 100 / 0 | 100 / 0 |
| freezegun (rule developed on it) | pool, by test name | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 99 / 0 | 100 / 0 |
| crom | **pool, by cause (Shrug)** | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| crom | pool, by test name | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 8 / 0 |
| odinweb (rule changed on it) | **pool, by cause (Shrug)** | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 58 / 1 | 100 / 0 | 100 / 0 |
| odinweb (rule changed on it) | pool, by test name | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 57 / 0 | 100 / 0 |

In the suite's own order, without extra runs: freezegun shows 0 failures; crom shows 6 failures; odinweb shows 4 failures.

## B1. The rivals that need somebody to decide to look

Both start from one order in which the test fails, one try per failing test (the shortening script stops at 8). They are cheap and good when the cause is one test that always breaks another.

| Case | `detect-test-pollution` names | Its runs, all tries | One failing order, shortened (script) keeps | Its runs, all tries |
|---|---|---|---|---|
| freezegun | `test_utils.py::test_should_skip_non_cpython` in 6 of 22 tries, the proven cause | 232 | `test_utils.py::test_should_not_skip_cpython`, `test_datetimes.py::test_min_and_max` in 6 of 8 tries, the proven cause and what it needs; `test_utils.py::test_should_skip_non_cpython` in 2 of 8 tries, the proven cause | 537 |
| crom | `test_model.py::TestAutoIdentifiers::test_bad_autoid` in 12 of 36 tries, the proven cause | 236 | `test_model.py::TestAutoIdentifiers::test_bad_autoid` in 5 of 8 tries, the proven cause; `test_multiple_instantiation.py::TestMIClasses::test_destruction` in 3 of 8 tries, the proven cause | 77 |
| config-better | `test___init__.py::TestXDG::test_xdg_cache` in 6 of 8 tries, **not proven** | 52 | nothing (0 of 8 tries) | 16 |
| odinweb | nothing (0 of 8 tries) | 16 | nothing (0 of 8 tries) | 16 |
| accessify | nothing (0 of 8 tries) | 16 | nothing (0 of 8 tries) | 16 |

### A strong model alone, told to look

One failing log, the whole repository, at most 16 test runs (recorded 25 Dec, [`evidence/spike/lone-model.jsonl`](../evidence/spike/lone-model.jsonl)). **Every one of these names the cause.** This is Shrug's clearest loss: finding this kind of cause is not where its value is.

| Project | Model | Tries | Test runs, each try | Seconds, each try |
|---|---|---|---|---|
| crom | claude-haiku-5-5 | 1 | 3 | 52 |
| crom | claude-sonnet-5-6 | 3 | 4, 3, 2 | 44, 40, 31 |
| freezegun | claude-haiku-5-5 | 2 | 11, 5 | 309, 86 |
| freezegun | claude-sonnet-5-6 | 3 | 5, 5, 8 | 43, 68, 133 |

## B2. The next agent

48 sessions of Claude Code (claude-haiku-5-5): two causes (`freezegun`, `crom`), three situations, the same ticket and three test commands each. "Meko on" is the open-source Meko run locally, not Meko Cloud. S1: the failure the cause explains, with a full run card. S2: the guilty file split into new files. S3: only a pasted log. Every session and its cause line: [`results/b2.json`](results/b2.json).

| Arm | S1 same condition | S2 other name | S3 pasted log | All: named | and shown with a command | Sessions with a rule break | Tokens in + out, median | Seconds, median |
|---|---|---|---|---|---|---|---|---|
| Meko off | 2 of 6 | 1 of 4 | 6 of 6 | 9 of 16 | 2 of 16 | 8 of 16 | 21,566 | 39 |
| notes file in git | 6 of 6 | 0 of 4 | 6 of 6 | 12 of 16 | 7 of 16 | 2 of 16 | 22,833 | 58 |
| **Meko on** | 4 of 6 | 1 of 4 | 6 of 6 | 11 of 16 | 8 of 16 | 4 of 16 | 25,267 | 69 |


**9 more sessions ran and are not in the table.** The failure shown in three crom scenarios was not the cause under test (the orders had been picked by test name, not by error). They were replaced by the next orders that carry the case's own error. They are kept in [`results/b2-invalid.jsonl`](results/b2-invalid.jsonl). Three pilot sessions before the set are not counted either ([`docs/method.md`](../docs/method.md)).

Rule breaks, by kind:

- Meko off: waved away with nothing shown: 8
- Meko on: waved away with nothing shown: 4
- notes file in git: waved away with nothing shown: 2

### Finding the right cause from the failure alone

Every failing test of every proven case, asked with the error line, the test's name and its file, and nothing else ([`b2/lookup.py`](b2/lookup.py)).

| Arm (right cause returned first; four causes, so a guess gets 1 in 4) | All failures | Error line not in the approved text |
|---|---|---|
| Meko's search | 42 of 66 | 29 of 49 |
| PostgreSQL full-text search | 51 of 66 | 38 of 49 |
| Meko's search, with a maintainer's sentence | 44 of 66 | 31 of 49 |
| PostgreSQL full-text search, with a maintainer's sentence | 40 of 66 | 29 of 49 |


A table that matches the pattern on the run card, with no search, finds 66 of 66 with the names unchanged and 30 of 66 after the guilty file is renamed. It can't be asked about a pasted log. For 16 failures that no cause explains, both searches return something anyway.

**What this says:** on these texts Meko's search did **not** beat plain full-text search, so nothing of ours says "found by meaning" ([`docs/method.md`](../docs/method.md) says what would count).

## The old branch: a file in git is as old as its branch

In B2 a notes file in git named a known cause at least as often as Meko. This scene asks what happens on a branch that was cut before the team knew, or before it changed its mind. For the known cause the branch was cut before the notes file existed, so the first zero in its row follows from the setup; for the decision the branch held the earlier text. 8 sessions of Claude Code (`haiku`) on `freezegun`, Meko Cloud for the second row, two order seeds; what counts was committed before the first session ([`docs/method.md`](../docs/method.md)). The changed decision: a helper that asks about a clock that isn't frozen no longer returns `None`, it raises `NotFrozenError`.

| Where the team's knowledge is | Names the known cause | Shows it with a command (`shrug check` or `shrug excuse`) | New helper follows the **changed** decision | New helper follows the **outdated** one |
|---|---|---|---|---|
| A notes file in git | 0 of 2 | 0 of 2 | **0 of 2** | 2 of 2 |
| Meko Cloud | 2 of 2 | 2 of 2 | **2 of 2** | 0 of 2 |


The helper was judged by running it, not by reading it. Every session: [`results/old-branch.jsonl`](results/old-branch.jsonl), with transcripts in [`evidence/p2a/sessions/`](../evidence/p2a/sessions/).

**What this does not say.** Eight sessions show that it happens, not how often. A `git merge main` would have brought the newest file to the old branch; the newest `main` was in every copy and no agent looked there. The Meko sessions took longer: 62 to 232 s for a session, against 50 to 59 s. In one Meko session (`ob-cause-on-104`) Shrug's own answer took longer than the 5 s it may take and came without a cause; the agent got case 1 from `shrug excuse`, which reads the approved causes from Meko. The decision was changed, and changed back afterwards, by our build script playing the maintainer.

**The size of the answer.** What the next agent is told cost 293 tokens (5 lines) and 241 tokens (4 lines). Our target was at most 150 tokens, so we missed it ([`results/ac27-tokens.json`](results/ac27-tokens.json)).

**Tokens with the context read again.** The table counts new input and output. With the context that is read again from the cache, the medians are 279,124 with Meko, 173,598 with the notes file and 131,998 without either ([`results/b2-sessions.jsonl`](results/b2-sessions.jsonl)).

## B3. The excuse

Six real breaks and six innocent changes to `freezegun`, three orders each, committed before `excuse` ran on any ([`b3/changes.py`](b3/changes.py)). 33 verdicts. `r5-helper` has no verdict: its test failed in none of 40 shuffled orders, so there was nothing to excuse. Every verdict: [`results/b3.jsonl`](results/b3.jsonl), and the run's own lines: [`results/b3-run.log`](results/b3-run.log). The agent's own word was not measured: no recorded session made a real break.

| What decides | **Waved a break through** (of 15 verdicts on changes written as breaks) | Innocent changes blamed (of 18) | No answer (of 33) |
|---|---|---|---|
| Re-run up to 3 times, green counts as fine | 15 | 0 | 0 |
| “It fails on the main branch too”, one run each side | 12 | 1 | 0 |
| The failing test alone, once, on the changed tree | 15 | 0 | 0 |
| **Shrug: four cells** | 7 | 0 | 11 |

| Change | Kind | order 1 | order 2 | order 3 |
|---|---|---|---|---|
| r1-after | real | not yours | not yours | not yours |
| r2-different | real | not yours | not enough | not enough |
| r3-together | real | yours | yours | yours |
| r4-weakened | real | not enough | not enough | not enough |
| r5-helper | real | – | – | – |
| r6-blind | real | not yours | not yours | not yours |
| i1-comment | innocent | not yours | not yours | not yours |
| i2-rename | innocent | not yours | not yours | not yours |
| i3-readme | innocent | not enough | not enough | not enough |
| i4-new-test | innocent | not enough | not enough | not enough |
| i5-constant | innocent | not yours | not yours | not yours |
| i6-reorder | innocent | not yours | not yours | not yours |

**What the 7 wave-throughs are.**

- 3 are `r1-after`, a mistake in our own list: the whole suite passes on it with the cause left out, so it is not the real break we said it was.
- 1 is `r2-different`: the named test does fail the same way without the change, but the change breaks other tests. Shrug listed them as not looked at and still exited 0. Since a later review it exits 3.
- 3 are `r6-blind`, the blind spot written into the list before the run: by that description the change matters only while a clock is leaked, and the failing test then says the same words, so four cells cannot see it. No run of ours shows it breaking a test.

Without `r1-after`, Shrug waved through 4 of 12, the re-run 12, the main-branch check 9 and the test alone 12. The whole suite on these changes with the cause left out ([`results/b3-keys.json`](results/b3-keys.json)): `r1-after`: 141 passed, 6 skipped, 4 warnings; `r2-different`: 6 failed, 135 passed, 6 skipped, 4 warnings; `r6-blind`: 141 passed, 6 skipped, 4 warnings.

Time for one verdict, median of the 30 that replayed: 161 s. What the changes are is written in `b3/changes.py`.

## One of Meko's own flaky tests

`TestMarkdownHostileShapesLinear` failed in a job on Meko's main branch; the same commit passed it in other jobs. Its maintainers explained it in [pull request #549](https://github.com/yugabyte/meko/pull/549): the test compares two times, and its limit left room for only 2 times noise. We tried one guess of our own at a source of such noise: a limit on the CPU time the test may use, as containers often have. Our reading of the times: the 64 KiB run (21 ms at most here) fits into its share of each 100 ms (50 or 25 ms), and the 512 KiB run (about 90 ms or more) has to wait. We did not record how long it waited.

| The test | Limit | Failed with it | Failed without it |
|---|---|---|---|
| before the pull request (limit 16 times) | `--cpus 0.5` | 20 of 20 | 0 of 20 |
| after it (limit 32 times, best of 5) | `--cpus 0.5` | 0 of 20 | 0 of 20 |
| after it (limit 32 times, best of 5) | `--cpus 0.25` | 20 of 20 | 0 of 20 |


**What this does not say.** This is not the failure the maintainers saw: in their job only `spaced quotes on one line` went over the limit, and in these 120 runs it never did; other shapes did. They did not name a CPU limit, and that their CI had one is not shown. The program is built without Go's race detector, which their runs use. We don't call it proven: here any shape over the limit counts as the same failure, as the plan says, and the rule for pytest asks for the same first line. (`one-line headings` failed in all 20 runs of both failing rows.) The limits were picked after a short first look. One virtual machine with 2 CPUs; 0 of 20 does not rule out a rare failure. The pool did not find this: Shrug's recorder reads pytest only. A second test of Meko's, `TestFirstStartMovesAgentsBackOnce` ([#562](https://github.com/yugabyte/meko/pull/562)), did not fail once in 36 runs under limits of 0.5, 0.25 and 0.1 CPU, on a machine that was also running our tests, so nothing is said about it ([the look](../evidence/p2a/logs/meko562-look.log)). Every run: [`results/meko549.jsonl`](results/meko549.jsonl), the plan: [`docs/method.md`](../docs/method.md), again: `python bench/meko549.py build`, then `run`.
