# Changelog

The version is the one in `pyproject.toml`. A tag becomes a [release](https://github.com/edycutjong/shrug/releases) only if CI passed on its commit (`.github/workflows/release.yml`).

## Unreleased

- The builder of Shrug approved case 1 on 28 December 2026, so the shared entry no longer says "simulated". The approvals in the recorded sessions stay marked as given by a script.

## v0.1.0 (27 December 2026)

First release, built for ContextCon: Remember Everything.

**What it does.** Coding agents wave failing tests away and re-run them. Shrug wraps pytest, pools the runs of every agent in a [Meko](https://github.com/yugabyte/meko) datapack, names a suspect by arithmetic, proves it with 20 runs with it and 20 without, and after an approval tells the next agent.

- `shrug run` records which tests ran in which order. Same output and exit code as plain pytest.
- `shrug pool` and `shrug prove` find a suspect and test it.
- `shrug approve`, `check`, `recheck` and `retire` share a cause, confirm it, and withdraw it.
- `shrug excuse` tests the sentence "not my change". It is not a safety gate.
- The live page runs real tests in your browser: <https://shrug.edycu.dev>. Judges can start at <https://shrug.edycu.dev/judge>.

**Install** in the environment your tests run in: `pip install <the .whl file below>`, with `mcp` beside it for Meko: `pip install "mcp>=1.9,<2"`.

**Check where a file was built:** `gh attestation verify <file> --repo edycutjong/shrug`

**Known limits.** pytest only. It needs dozens of runs and often names nothing. No person has approved a cause yet: in our runs a script did, and the records say "simulated". [All ten](https://github.com/edycutjong/shrug#honest-limits-10), and [every result, losses included](https://github.com/edycutjong/shrug/blob/main/bench/RESULTS.md).
