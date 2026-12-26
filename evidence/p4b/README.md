# Evidence: what a review of the finished entry asked for

| File | What it shows |
|---|---|
| `logs/approve-names-the-approver.log` | Case 1 withdrawn and approved again, so that the shared entry says who approved it: a script, marked "simulated". Before that, only the case file said so. |
| `logs/try-without-a-key.log` | The README's steps without a key, in a clean container, with the case file fetched out of Meko through our page. Shrug now says which case the failure looks like, and `shrug check` confirms it. |
| `case-versions.json` | The ten versions of case 1 in Meko's artifacts, with their hashes: proven once, approved five times, withdrawn four times. |
| `meko-tools.json` | The tools Meko Cloud offers our key, from `tools/list`: 49, none for Postgres. |
| `idoft.json` | [IDoFT](https://github.com/TestingResearchIllinois/idoft), a public research list, names 15 tests of `freezegun` (at an earlier version) that another test can break. All 15 failed in our runs too, 14 of them belong to case 1. |
| `answer-times.json` | How long Shrug took to answer after a failed run in the agents' sessions, and how often it gave up. |
| `rules.json` | Of 11 sessions that had the team's testing rules through Meko, none broke a rule; of 8 without, all 8 broke one or more. One of the counted rules is "leave no failure unproven", which an agent without Shrug can hardly keep, so we don't put this on the page. |

`scripts/evidence_p4b.py` writes the JSON files from the recorded sessions and the call log.
