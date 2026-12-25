# First experiments, 25 December 2026

| File | What it shows |
|---|---|
| `chains-freezegun.log` | 14 failing tests, each run 5 times after `tests/test_utils.py` and 5 times without it. Two need only that file; the others also need `test_min_and_max` in between |
| `runs60.sh`, `recp.py`, `Dockerfile` | how the 60 runs in `data/runs/` were made |
| `browser/run.log` | the same tests in Chromium, Firefox and WebKit through Pyodide, a fresh worker for every run |

`../meko-calls.jsonl` lists every call we have made to Meko: time, tool, purpose, and whether it ran on Meko Cloud or on a local open-source Meko. It never holds the key.
