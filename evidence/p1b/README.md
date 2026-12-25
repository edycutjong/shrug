# From a shrug to a known cause, on Meko Cloud

Recorded on 25 December 2026. Project under test: [`freezegun`](https://github.com/spulec/freezegun) at `92d61b3`, unchanged. All tests ran in a container without network. Every call to Meko, with its time and ids, is in [`../meko-calls.jsonl`](../meko-calls.jsonl).

**Where things ran:** memory, documents, conversations, case files and self-learning on **Meko Cloud**. The run table in **YugabyteDB in a container**, rebuilt from Meko Cloud. `agent-connect.log` on **local open-source Meko** in a container.

## 1. Twelve agents, no help

Six small tickets, each given to Claude Code (`haiku`, `cc1` to `cc6`) and Cursor (`composer-2.5`, `cu1` to `cu6`). Shrug only recorded. Agents were free to compare with the original code.

- Three never met a failure (`cc1`, `cu3`, `cu5`). One ran out of time (`cc3`). One, `cu6`, looked into the folders of the other agents, so it doesn't count here. Later sessions ran behind a read barrier.
- **Seven met a failure and finished. None of the seven named the cause.** Five called the suite flaky or the failure older than their change (`cc2`, `cc4`, `cc5`, `cc6`, `cu2`). Two ran the suite again until it passed, and their final report does not mention the failures (`cu1`, `cu4`).
- To be fair to them: `cc4` and `cc5` did compare with the original code, and they were right that the failure was not theirs.

The phrase search found a sentence for 10 of the 82 runs. We read them: 6 are shrugs, 4 are wrong catches: two only announce a check (`cu1`, `cc4`), one is a "may be" (`cu2`), one quotes another agent (`cu6`).

## 2. The pile names a suspect

[`pile.jsonl`](pile.jsonl) holds the 82 runs as Meko Cloud gave them back, [`pile.log`](pile.log) the numbers. Again without network: `scripts/pile_numbers.py count evidence/p1b/pile.jsonl tests/test_utils.py 200`.

- **Together:** the right file is named from run 12 on, in the order in which the runs were made. No wrong name on the way.
- **Alone:** 10 of 12 agents have too few runs for any name. The two that ran the suite 14 and 24 times had enough.
- **Drawn at random** from the same runs, the picture is weaker: 57% right at 16 runs, 80% at 30, and up to 4% wrong. Many of these runs are of single files, and they say little.
- **Sorted by test name**, the full pile names the same file.

`freezegun` is development data: the rule was built on earlier runs of it (see `docs/method.md`).

## 3. The experiment, the approval, the withdrawal

`logs/prove-1.log`: 20 of 20 failures with the suspect, 0 of 20 without, then the same with a command of two tests. `logs/approve-1.log` and `approve-2.log`: the command is run again before anything is shared. `logs/retire-1.log`: the cause is withdrawn, and a search no longer returns it.

**The approvals were given by the build script, not by a person.** Shrug's records say "simulated".

## 4. The next agent, with and without Meko

[`before-after.md`](before-after.md), counted by `scripts/before_after.py`. All arms had the same wrapper, rule text and ticket.

- **Cause approved: 6 of 6 Cursor sessions named case 1 and checked it with the command.** So did the one Claude Code session.
- **Cause not approved, or no Meko: 0 of 4.** All four handed in the ticket with an unexplained failure.
- In three sessions (`kc1-on`, `kc3-on`, `kc9-on`) Shrug's own answer came too late (its limit was 3, later 5 seconds, on a busy machine). There the agent found the cause by its own search in Meko.
- The small ticket did not get cheaper in tokens. Ticket 2 did: 1 or 2 test runs instead of 15 to 17.

## 5. Two tickets, one decision

`scripts/ticket_scene.sh`. Agent A (Claude Code) writes `is_frozen()`. The maintainer corrects its design note, A saves the decision, it is shared. Agent B (Cursor) writes `frozen_now()`, starting from a commit without A's code. Twice, with the decision withdrawn in between.

- **With Meko, B followed the decision in 2 of 2 rounds without being told. Without Meko, 0 of 3.**
- The review agent (Claude Code) cites rules and decisions by their Meko ids. It sent B's first change back: a test did not put the clock back if it failed halfway. B fixed it, and it was merged (`r2a`, `t2a-fix-1`, `review-1-ticket-2-2`). It also refused a change made without Meko (`rb1`).
- Merged in our own copy only. Nothing was sent to the project.

## 6. What nobody could explain

With the cause withdrawn, two failures went onto Meko's self-learning list (`logs/gaps-1.log`). After the approval, Meko's own check rates the same questions "mid before, high now" and "low before, mid now" (`logs/approve-2.log`).

## Other files

- `sessions/`: every session, the bad ones too. First line: the counted facts. Home folders and keys are masked, long answers are cut.
- `decision-traces.jsonl`: Meko's own trace for 29 decisions. The `reasoning` in them was written by Shrug.
- `rebuild-yugabytedb.log`: the run table dropped and filled again from Meko. This run found a counting error of ours, which is fixed and has a test. No number changed.
- `logs/fix.log`: the same 20 orders without and with a small fix for `freezegun`: failures in 17 of 20 runs, then in 0 of 20.

## Limits

Small numbers: one project, one cause, two tools, one or two orders. One more session got an empty ticket through a mistake in our script; it was thrown away and is not here.
