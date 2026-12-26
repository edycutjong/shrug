# Evidence: what is left without Meko

[`without-meko.log`](without-meko.log) is all 16 `shrug` commands with Meko switched off, each with its exit code and its last lines, by [`scripts/without_meko.sh`](../../scripts/without_meko.sh). The lower street of [`docs/architecture.png`](../../docs/architecture.png) is drawn from it, and `tests/test_architecture.py` checks the exit code of every step that is struck out there.

It ran on 26 December 2026 in a container without network, in a checkout of `freezegun` at `92d61b3` with one harmless commit on top (the first lines of the log). Case 1 (`../p1b/case-1.json`) was in the folder, except for the last three commands, which ran in a new `.shrug/`.

Exit codes: 0 done, 1 pytest's own code for a failed test, 3 not enough to say, 7 no verdict. `shrug send` ends with 0 and says that nothing was sent. The session file for `shrug collect` was made for this log.
