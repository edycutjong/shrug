# Benchmarks

Built by `python bench/table.py` from the files beside it. The method and its thresholds were fixed before the first run: [`docs/method.md`](../docs/method.md), with every later change labelled there.

## B1. What could be proven

| Case | Tests that failed in 60 runs | Pool of 60 says | Proven cause (the answer key) | Nominated by | Experiment runs |
|---|---|---|---|---|---|
| freezegun (rule developed on it) | 22 | suspect | `test_utils.py` | the pool | 88 |
| crom | 36 | late | `test_model.py::TestAutoIdentifiers::test_bad_autoid`, `test_multiple_instantiation.py::TestMIClasses::test_destruction` | shortening script | 168 |
| config-better | 12 | late | none | nobody | 40 |
| odinweb | 14 | suspect | `test_swagger.py::TestSwaggerSpec::test_get_swagger` | the pool | 104 |
| accessify | 12 | not enough | none | nobody | 0 |

## B1. Piles of runs: how often the right cause is named

Each cell is **right / wrong**, in percent, of 900 piles drawn without replacement from the case's 60 recorded runs (seeds 1, 2, 3). The rest named nothing. One agent that pays for n runs itself has the same numbers as a pool of n.

| Case | Arm | 3 runs (one agent, Meko off) | 8 | 12 | 14 | 16 | 20 | 30 |
|---|---|---|---|---|---|---|---|---|
| freezegun | **pool, by cause (Shrug)** | 0 / 0 | 5 / 1 | 58 / 2 | 81 / 1 | 95 / 0 | 100 / 0 | 100 / 0 |
| freezegun | pool, by test name | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 99 / 0 | 100 / 0 |
| crom | **pool, by cause (Shrug)** | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| crom | pool, by test name | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 8 / 0 |
| odinweb | **pool, by cause (Shrug)** | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 58 / 1 | 100 / 0 | 100 / 0 |
| odinweb | pool, by test name | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 57 / 0 | 100 / 0 |

In the suite's own order, without extra runs: freezegun shows 0 failures; crom shows 6 failures; odinweb shows 4 failures.

## B1. The rivals that need somebody to decide to look

Both get one order in which the test fails, one try per failing test (up to 8). They are cheap and good when the cause is one test that always breaks another.

| Case | `detect-test-pollution` names | Its runs, all tries | One failing order, shortened (script) keeps | Its runs, all tries |
|---|---|---|---|---|
| freezegun | `test_utils.py::test_should_skip_non_cpython` in 6 of 22 tries, the proven cause | 232 | `test_utils.py::test_should_not_skip_cpython`, `test_datetimes.py::test_min_and_max` in 8 of 8 tries, the proven cause and what it needs | 537 |
| crom | `test_model.py::TestAutoIdentifiers::test_bad_autoid` in 12 of 36 tries, the proven cause | 236 | `test_model.py::TestAutoIdentifiers::test_bad_autoid` in 8 of 8 tries, the proven cause | 77 |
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

Not measured yet.

## B3. The excuse

Not finished: 11 of 36 verdicts.
