# Evidence: the old branch, a cause that goes out of date, and the numbers on the pictures

| File | What it shows |
|---|---|
| `sessions/ob-cause-*` | Four agents on a branch cut before the team's notes file existed. The two that could only have had the file name no cause; those with Meko name case 1 and show it with `shrug excuse` or `shrug check`. |
| `sessions/ob-decision-*` | Four agents after the team changed a decision. Those with the outdated notes file code the outdated rule; those with Meko code the changed one. |
| `logs/recheck.log` | `shrug recheck` on the commit the cause was proven on ("Still holds"), then on the same commit with our fix ("It no longer holds", exit code 5). |
| `logs/retire.log`, `logs/approve-again.log` | A cause is withdrawn, then approved again because the main branch still has it. |
| `logs/weekly-job.log` | The steps of the weekly job `.github/workflows/proofs.yml`, run by hand in a container on the project's newest version. The job has not run on GitHub yet. |
| `logs/meko549.log`, `logs/meko562-look.log` | What `bench/meko549.py run` printed (every run: `bench/results/meko549.jsonl`), and a short look at a second test of Meko that did not fail in 36 runs. |
| `logs/try-without-a-key.log` | The README's steps without a key, in a clean container, with this repository mounted instead of cloned: the failure, then `shrug check` with the case file. |
| `picture-numbers.log` | 464, 417, 47, 28, 82, 12 and 7: the counts of runs and failures on the pictures, by `scripts/picture_numbers.py`. The "20 of 20" and "0 of 20" on the animated one are in [`../p1b/case-1.json`](../p1b/case-1.json) and `logs/recheck.log`. |

The scene was written down before its first session ([`docs/method.md`](../../docs/method.md)); its table is in [`bench/RESULTS.md`](../../bench/RESULTS.md). The maintainer in it was our build script, and the records say "simulated".
