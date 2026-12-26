# Evidence: the old branch, a cause that goes out of date, and the numbers on the pictures

| File | What it shows |
|---|---|
| `sessions/ob-cause-*` | Four agents on a branch cut before the team's notes existed. Those with the notes file name no cause; those with Meko name case 1 and show it with `shrug excuse` or `shrug check`. |
| `sessions/ob-decision-*` | Four agents after the team changed a decision. Those with the outdated notes file code the outdated rule; those with Meko code the changed one. |
| `logs/recheck.log` | `shrug recheck` on the commit the cause was proven on ("Still holds"), then on the same commit with our fix ("It no longer holds", exit code 5). |
| `logs/retire.log`, `logs/approve-again.log` | A cause is withdrawn, then approved again because the main branch still has it. |
| `logs/weekly-job.log` | The steps of the weekly job `.github/workflows/proofs.yml`, run by hand in a container on the project's newest version. The job has not run on GitHub yet. |
| `picture-numbers.log` | 464, 417, 47, 28, 82 and 12: every number on the share image, the banner and the animated picture, counted by `scripts/picture_numbers.py`. |

The scene was written down before its first session ([`docs/method.md`](../../docs/method.md)); its table is in [`bench/RESULTS.md`](../../bench/RESULTS.md). The maintainer in it was our build script, and the records say "simulated".
