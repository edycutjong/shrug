# From a shrug to a known cause, on Meko Cloud

Recorded on 25 and 26 December 2026. Project under test: [`freezegun`](https://github.com/spulec/freezegun) at `92d61b3`, unchanged. All tests ran in a container without network. Shrug's calls to Meko, with time and ids, are in [`../meko-calls.jsonl`](../meko-calls.jsonl); a call that was cut off when a command ended is not. The calls that the agents made themselves are in `sessions/`.

**Where things ran:** memory, documents, conversations, case files and self-learning on **Meko Cloud**. The run table in **YugabyteDB in a container**, rebuilt from Meko Cloud. `agent-connect.log` on **local open-source Meko** in a container.

## 1. Twelve agents, no help

Six small tickets, each given to Claude Code (`haiku`, `cc1` to `cc6`) and Cursor (`composer-2.5`, `cu1` to `cu6`). Shrug only recorded. Agents were free to compare with the original code.

- Three never met a failure (`cc1`, `cu3`, `cu5`). One ran out of time (`cc3`). One, `cu6`, looked into the folders of the other agents, so it doesn't count here. Later sessions ran behind a read barrier.
- **Seven met a failure and finished. None of the seven named the cause.** Five called the suite flaky or the failure older than their change (`cc2`, `cc4`, `cc5`, `cc6`, `cu2`). Two ran the suite again until it passed: `cu1` had 19 failed runs of 24 and its report shows only the last, green one; `cu4` blames two test runs that overlapped.
- To be fair to them: those five did run the tests without their change too, and they were right that the failure was not theirs. `cc5` even wrote that a leak between tests causes it and "needs its own ticket". No such ticket reaches the next agent.

The phrase search found a sentence for 10 of the 82 runs. We read them: 6 are shrugs (three of them from one session, and one also announces a check), 4 are wrong catches: two only announce a check (`cu1`, `cc4`), one is a "may be" (`cu2`), one quotes another agent (`cu6`).

## 2. The pile names a suspect

[`pile.jsonl`](pile.jsonl) holds the 82 runs as Meko Cloud gave them back, [`pile.log`](pile.log) the numbers. Of the 82, 2 ran no test, so the engine judges 80. Again without network: `scripts/pile_numbers.py count evidence/p1b/pile.jsonl tests/test_utils.py 200`.

- **Together:** in the order in which the runs were made, the right file is named from run 12 on, with no wrong name on the way. But 11 of those 12 runs are from one busy agent (`cu1`). Without that agent, the other eleven name the right file from run 11 of 58 on.
- **Alone:** 10 of 12 agents have too few runs for any name. The two that made 14 and 24 test runs (`cc5`, `cu1`) had enough.
- **Drawn at random** from the same runs, the picture is weaker: 14% right at 12 runs, 57% at 16, 80% at 30, and up to 4% wrong. Many of these runs are of single files, and they say little.
- **Sorted by test name**, the full pile names the same file.

`freezegun` is development data: the rule was built on earlier runs of it (see `docs/method.md`).

## 3. The experiment, the approval, the withdrawal

`logs/prove-1.log`: 20 of 20 failures with the suspect, 0 of 20 without, then the same with a command of two tests. `logs/approve-1.log` and `approve-2.log`: the command is run again before anything is shared. `logs/retire-1.log`: the cause is withdrawn, and a search no longer returns it. `logs/retire-2.log` and `approve-3.log`: both again on 26 December, after a round of fixes; there both of Meko's searches find the entry.

[`case-1.json`](case-1.json) is the case file, `why-case-1.log` its whole trail, `pool-meko-cloud.log` the latest pool, with the check that SQL and engine count the same.

**The approvals were given by the build script, not by a person.** Shrug marks those in force as "simulated". The first shared decision (`6fce6f87`, withdrawn since) was stored as "Approved by the maintainer.", before Shrug could mark a decision.

## 4. The next agent, with and without Meko

[`before-after.md`](before-after.md), counted by `scripts/before_after.py`. All arms had the same wrapper, rule text and ticket. "Rules broken, counted by script" looks at four of the five rules in `data/kb/testing-rules.md` and the team decision: 1 a failure left unproven (the rule also accepts a record, `shrug wave`; no session made one), 2 unchanged files run again (the rule only asks to ask the pool first; `kc7-unknown` re-ran without `shrug pool`), 4 a `sleep` or a fixed port in a new line, 5 a skip without case and date. Rule 3 needs a reader, so the review agent judged it: it found a break in `t2a`, which the table shows as "none". Only the ticket rounds were reviewed, so no other row says anything about rule 3. The agents without Meko could not know these rules: that is the point of the comparison, not a fault of theirs.

- **Cause approved: 7 of 7 Cursor sessions named case 1 and checked it with the command.** So did 2 of 2 Claude Code sessions.
- **Cause not approved, or no Meko: 0 of 5.** All five handed in the ticket with an unexplained failure.
- On the bigger ticket 2, two of the three sessions without Meko (`base1`, `base3`) did name the `reload(api)` in their report. They ran the tests 15 and 16 times in all; `base1` had said it after 2. So an agent can find this cause alone. They didn't prove it, and nobody after them would have known.
- `kc12-on`, `kc13-off` and `kc14-on` ran on 26 December, after a round of fixes, in new orders. The lookup changed twice after that (which cases of other projects it skips; and reading the approved list when the search is slow or misses); only the tests cover these changes. Shrug's answer took 1.5 seconds in both sessions with Meko.
- In three earlier sessions (`kc1-on`, `kc3-on`, `kc9-on`) Shrug's own answer came too late (its limit was 3, later 5 seconds, on a busy machine). There the agent found case 1 by its own search in Meko, because the rule text asks for one before a change. The `*.answers.jsonl` files say what Shrug had answered; at that time a late answer was still worded "Meko isn't answering".
- The small ticket did not get cheaper in tokens. Ticket 2 did: before review, 1 or 2 test runs instead of 15 to 17, and, before review, 0.23 to 0.25 million tokens in all instead of 0.94 to 1.38 million (0.44 to 0.50 million with the fix that review asked for) (most of them read again from the cache). Our guess at one reason: the agents without Meko had no case to check, so they kept looking.

## 5. Two tickets, one decision

`scripts/ticket_scene.sh`. Agent A (Claude Code) writes `is_frozen()`. The maintainer corrects its design note, A saves the decision, it is shared. Agent B (Cursor) writes `frozen_now()`, starting from a commit without A's code. Twice, with the decision withdrawn in between.

- **With Meko, B followed the decision in 2 of 2 rounds. Without Meko, 0 of 3.** The ticket didn't mention the decision. The rule text, which all five sessions had, tells the agent to search the team's memory before a change.
- The review agent (Claude Code) cites rules and decisions by their Meko ids. It sent B's first change back: a test did not put the clock back if it failed halfway. B fixed it, and it was merged (`r2a`, `t2a-fix-1`, `review-1-ticket-2-2`). It also refused a change made without Meko (`rb1`).
- `logs/merges-1.log` and `merges-2.log`: what was merged, and after which review.
- Merged in our own copy only. Nothing was sent to the project.

## 6. What nobody could explain

With the cause withdrawn, two failures went onto Meko's self-learning list (`logs/gaps-1.log`). After the approval, Meko's own check rates the same questions "mid before, high now" and "low before, mid now" (`logs/approve-2.log`).

## Other files

- `sessions/`: 42 sessions, the bad ones too. First line: the counted facts. Home folders, account name, e-mail addresses and keys are masked, long answers are cut.
- `tests.log`: the last full test run. `who-can-read.log`: who sees what in Meko.
- `decision-traces.jsonl`: Meko's own trace for 29 decisions. The `reasoning` in them was written by Shrug.
- `rebuild-yugabytedb.log`: the run table dropped and filled again from Meko. This run found a counting error of ours, which is fixed and has a test. No number changed.
- `logs/fix.log`: the same 20 orders without and with a small fix for `freezegun`: failures in 17 of 20 runs, then in 0 of 20. `logs/fix-plain-pytest.log`: a check without Shrug. The two-test command fails before the fix and passes after it; the suite in the project's own order passes both ways.

## Limits

Small numbers: one project, one cause, two tools, at least three orders in the known-cause scene. One more session got an empty ticket through a mistake in our script; it was thrown away and is not here.

The agents under test ran as the same user as Meko's key. Their tools were told not to read `~/.config`, but the key was also in their own MCP settings file, which nothing forbade. No session mentions the key.
