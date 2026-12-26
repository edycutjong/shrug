# Evidence: the live site and the review before a merge

| File | What it shows |
|---|---|
| `paste-command.log` | The two commands a visitor pastes, in a fresh clone of `spulec/freezegun` at `92d61b3`: the test passes alone and fails after one other test. |
| `rerun-live.log` | The browser re-run on the live site: 5 runs each in Chromium, Firefox and WebKit, a new browser context every time, with the seconds. |
| `rule27.log` | The live site in a fresh, logged-out browser at 1440 and 375 px, including what it shows when the Meko read is made to fail. |
| `download-size.log` | What the browser downloads for the first run. |
| `tests.log` | The last full test run: three Python versions, the web app and the database tests. |
| `sessions/rv-innocent.*` | A review agent meets a failure its change did not cause: `shrug excuse` answers "not yours" and the agent's verdict is "merge". |
| `sessions/rv-break.*` | The same review script with a real break that also shows only while the known cause is there: `shrug excuse` answers "yours" and it asks for changes. |

The odd durations in the logs (`1326499197.58s`) are real output: the leaked clock also breaks pytest's own timer.

The review scene is run by `scripts/review_excuse.sh`. Benchmarks are in [`bench/RESULTS.md`](../../bench/RESULTS.md).
