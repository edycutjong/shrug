# Evidence: what a review of the finished entry asked for

| File | What it shows |
|---|---|
| `logs/approve-names-the-approver.log` | Case 1 withdrawn and approved again, so that the shared entry says who approved it: a script, marked "simulated". Before that, only the case file said so. |
| `logs/approve-as-written.log` | The same once more, so that the entry no longer calls a script's reason "the maintainer's words". |
| `logs/try-without-a-key.log` | The README's steps without a key, in a clean container, with the case file fetched out of Meko through our page. Shrug now says which case the failure looks like, and `shrug check` confirms it. |
| `case-versions.json` | The twelve versions of case 1 in Meko's artifacts, with their hashes: proven once, approved six times, withdrawn five times. |
| `meko-tools.json` | The tools Meko Cloud offers our key, from `tools/list`: 49, none for Postgres. |
| `idoft.json` | [IDoFT](https://github.com/TestingResearchIllinois/idoft), a public research list, names 15 tests of `freezegun` (at an earlier version) that another test can break. All 15 failed in our runs too, and all 15 trace back to `tests/test_utils.py`: each fails in 5 of 5 runs after that file and in 0 of 5 without it ([13 of them](../spike/chains-freezegun.log), [the other two](logs/chains-two.log)). 13 fail only when `test_min_and_max` has failed in between. |
| `answer-times.json` | How long Shrug took to answer after a failed run in the agents' sessions, and how often it gave up. |

`scripts/evidence_p4b.py` writes the JSON files from the recorded sessions and the call log.
