# First experiments, 25 December 2026

| File | What it shows |
|---|---|
| `chains-freezegun.log`, `chains.sh` | 14 of the 22 tests that failed in `data/runs/`, each run 5 times after `tests/test_utils.py` and 5 times without it. Two need only that file. Eleven also need `test_min_and_max` in between. `test_uuid1_past` also needs `test_uuid1_future`; it was not tried without `test_min_and_max`. The other eight were not tried this way yet |
| `dk.sh`, `Dockerfile`, `runs60.sh`, `recp.py`, `freezegun-60-raw.jsonl.gz`, `to_runs.py` | how the runs in `data/runs/` were made, with the first line of each error |
| `browser/run.log`, `run.mjs`, `worker.js` | `test_min_and_max` alone (passes) and after `tests/test_utils.py` (fails), and the chain to `test_uuid1_future`, in Chromium, Firefox and WebKit through Pyodide, a fresh worker for every run |
| `lone-model.jsonl`, `lone-model-prompt.txt` | nine tries of one model alone, told to look, with one failing log and at most 16 test runs: 5 on `freezegun`, 4 on `crom`. Per try: model, test runs, seconds, the tool's own cost figure and its last answer, word for word. All nine name the cause |
| `ci-local.log` | the CI steps in Linux containers (`scripts/ci_local.sh`) |

`../meko-calls.jsonl` lists the tool and REST calls our scripts made to Meko: time, tool, purpose, and whether it ran on Meko Cloud or on a local open-source Meko. Requests for the list of tools are not in it. It never holds the key.
