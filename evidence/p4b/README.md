# Evidence: what a review of the finished entry asked for

| File | What it shows |
|---|---|
| `logs/approve-names-the-approver.log` | Case 1 withdrawn and approved again, so that the shared entry says who approved it: a script, marked "simulated". Before that, only the case file said so. |
| `logs/approve-as-written.log` | The same once more, so that the entry no longer calls a script's reason "the maintainer's words". |
| `logs/approve-by-the-builder.log` | 28 December: withdrawn once more, then approved by a person, the builder of Shrug, after the 20 and 20 runs were repeated. The entry says "Approved by Edy Cu" and no longer "simulated". An AI assistant drafted the reason. The builder does not maintain `freezegun`. |
| `logs/try-without-a-key.log` | The README's steps without a key, in a clean container, with the case file fetched out of Meko through our page. Shrug now says which case the failure looks like, and `shrug check` confirms it. |
| `case-versions.json` | The fourteen versions of case 1 in Meko's artifacts, with their hashes: proven once, approved seven times (six by a script, the last by the builder), withdrawn six times. |
| `case-1-in-meko.json` | The same versions as Meko lists them. The last two are taken from here, because the builder's approval ran without our call log. |
| `meko-tools.json` | The tools Meko Cloud offers our key, from `tools/list`: 49, none for Postgres. |
| `idoft.json` | [IDoFT](https://github.com/TestingResearchIllinois/idoft), a public research list, names 15 tests of `freezegun` (at an earlier version) that another test can break. All 15 failed in our runs too, and all 15 trace back to `tests/test_utils.py`: each fails in 5 of 5 runs after that file and in 0 of 5 without it ([13 of them](../spike/chains-freezegun.log), [the other two](logs/chains-two.log)). 13 fail only when `test_min_and_max` has failed in between. |
| `rerun-live.log` | One press on the live page, five fresh browsers each in Chromium, Firefox and WebKit: the pass, the failure, and Meko's answer, 15 of 15. |
| `suite.log` | Formatting, lint, types and the Python tests on 3.10, 3.12 and 3.14, 220 passed and 8 skipped each (the 8 need a database). Run on the Mac itself: the container run (`scripts/ci_local.sh`) was broken off at 31% on 3.10 because the disk was nearly full. The slowness is a busy machine. |
| `answer-times.json` | How long Shrug took to answer after a failed run in the agents' sessions, and how often it gave up. |

`scripts/evidence_p4b.py` writes the JSON files from the recorded sessions and the call log.
