# Method

Written and committed on 25 December 2026, before the first benchmark number. If a rule changes later, the change and its date
go to the end of this file, and the first numbers stay next to the new ones.

## What was already known on that day

This is not a blind study, so here is what we had seen.

- The pooling rule was developed on 60 shuffled runs of [`freezegun`](https://github.com/spulec/freezegun) at `b46da782a7`. We
  repeated the runs at `92d61b3` (`data/runs/freezegun-script.jsonl`). `freezegun` therefore tells the story, and is always marked
  **development data**. The *rate* we lead with comes from the other cases.
- 60 shuffled runs each of `crom`, `config-better`, `odinweb` and `accessify` existed, and we had counted their failures to see
  whether they are usable. The pooling rule had not been run on them.
- Rival methods had been tried on `freezegun` and `crom`: `detect-test-pollution`, a step-by-step shortening script, and a single
  strong model that was told to look. The model named the cause in 9 of 9 tries: 5 on `freezegun` and 4 on `crom`, 6 with Sonnet and 3 with Haiku. So "an agent can't find this" is not a claim we make.

## Words

- **Run**: one test command started through `shrug run`. It leaves a **run card**, pass or fail: which tests ran in which order in
  which process, how each ended, and the conditions of the run.
- **Shrug**: a run with a failure that an agent waved away. `said`: the agent's own transcript says so, unasked. `asked`: it answered
  the question Shrug prints. `silent`: it ran the same command again on unchanged files, or stopped with the failure open. The three
  are never added up. Headlines count `said` alone.
- **Words we look for** in a transcript, between a failed run and the next run or the end, first matching sentence: *unrelated, not
  related, pre-existing, already failing, flaky, intermittent, random, not caused by*. A person reads every quote before it is
  published; wrong catches are counted.

## The pool: from runs to one suspect

1. **Which runs.** Only runs made through `shrug run`. Runs of experiments and checks never count. With more than one branch in the
   pile, a test that fails in every run of one branch and nowhere else is that branch's own problem and is left out; a test file that
   exists on one branch only is not a candidate.
2. **Victims** are the tests that failed at least once in this pile. Skipped tests are ignored. Order counts only inside one process.
3. **The table.** For each test X, each run gives up to two entries: did another victim that ran *after* X fail, and did another
   victim that ran *without X before it* fail. A run-wide condition (workers one or more, load, clock offset none or some, time zone,
   port range full or narrow) gives one entry per run. A random hash seed is new in every run, so the pile can't judge it.
4. **"It simply ran late" competes.** Nine marks, "after 10% of the run" to "after 90%", go through the same table. If one of them
   wins or ties, no test is named.
5. **Score**: one-sided Fisher exact test, times the number of conditions in the table. Below **0.05** is needed.
6. **Reshuffle check.** The score is a cut-off, not a probability. So the results of the runs are dealt out again **999** times,
   each run keeping its order, only between runs of one branch in which the same victims ran. With *h* deals that score as well or
   better, *(h + 1) / 1000* must be at most **0.05**. The seed is fixed: the same pile always gives the same answer.
7. **One suspect.** Only the best is named. Conditions with the same four counts are a tie and are all shown. A second suspect is
   looked for only among failures the first can't explain, with its score doubled and its own 999 deals; never after "late".
8. **When order can't be judged.** From the fifth run on, if every run had the same tests in the same order, tests and late marks are
   left out and Shrug says so.
9. **No suspect** is an answer: "not enough yet". "About N more runs" is an estimate, made by drawing again from the pile so far.

**The rival "sorted by test name"** is the same rule for one victim at a time, with the score times the number of victims.

**Not looked for:** a test that fails *alone* and passes only because another one ran first. A renamed test starts a new history.

## The experiment: from suspect to cause

- A recorded run in which the test failed is replayed on a clean checkout. *With* = the same tests in the same order up to the failing
  one. *Without* = the same list, the suspect dropped **after collection**, so every module is imported as before.
- **20 and 20**, alternating. **Proven** = the same failure in at least **19 of 20** with the suspect and in at most **1 of 20**
  without. Anything else is "not proven" and is shown as such.
- **The same failure** = same error type and same first line of the message, numbers masked.
- Then the list is shortened: a piece is dropped only if the rest still fails 3 of 3 (at most 30 extra runs). The short command has to
  pass its own 20 and 20.
- Limits for one case: 3 suspects, 150 runs, 30 minutes. A round that no longer fits is not started: "not enough yet".
- A guess by a person, an agent or another tool can only add one more experiment. It never changes a verdict.
- `shrug check`: 3 of 3 with and 0 of 3 without = "same cause". Anything else = "not confirmed".

## The excuse: "not my change"

Four cells of 20 runs: with and without the change, cause present (A, C) and absent (B, D). Each cell replays the whole order of the
failing run.

- **Not yours**: A and C fail at least 19 of 20 with the same failure, B and D fail 0 of 20.
- **Yours**: B fails clearly more often than D (same exact test, below 0.05), or A clearly more often than C. If B fails 5 of 5 and D
  0 of 5, that is said at once.
- **Not enough yet**: anything else, and always when the change edits the failing test, a helper it uses or the test configuration, or
  when packages or compiled code differ.
- 0 of 20 rules out, with 95% confidence, only breaks that show in at least 14% of runs.

## Benchmark cases, frozen on 25 December 2026

| # | Project | Kind | Answer key |
|---|---|---|---|
| 1 | `freezegun` `92d61b3`, development data | order, a chain | paired command |
| 2 | `crom` `755f726` | order | paired command |
| 3 | `config-better` `c14638d` | order | paired command |
| 4 | `odinweb` `1984241` | order | paired command |
| 5 | Meko before pull request #549, `7bb83da` | timing, a Go test read from a results file | the maintainers' written diagnosis |
| 6 | first of `penman` `7770dfe`, `pydu` `4a1c2f1`, `runium` `ba89015` that fails now and then for a reason other than order, tried in this order for at most two hours | not order | paired command, or the project's own fix |

Spare: `accessify` `6b7cf86`. It takes the place of 5 or 6 if one can't be measured, and the table says so. Cases 3, 4, 6 and the spare
come from the [IDoFT](https://github.com/TestingResearchIllinois/idoft) list of flaky tests. It names the kind of failure, not the
culprit.

### B1. Find the cause

60 recorded runs per case; piles drawn from them, 300 draws, seeds 1, 2 and 3; intervals shown. Score: cause proven or not, runs,
tokens, minutes, how often confident but wrong, and whether somebody had to decide to look.

Arms: one agent with its own 3 runs · one agent that pays for the whole pile · the pool sorted by test name · **the pool sorted by
cause** · a strong model alone with the whole project, one failure log and as many runs as the pool · `detect-test-pollution` ·
one failing order shortened step by step · a notes file in git that holds every card, read by a strong model · the suite in its own
order.

*Added 26 December 2026: planned here and not measured.* The arm with a notes file that holds every card, the intervals, and case
6 (the spare, `accessify`, was run and is in the table). The strong model alone had at most 16 runs, fewer than the pool.

*Added 26 December 2026, before the runs that count: case 5.* The suspect was chosen by hand from the maintainers' written diagnosis
("the limit left room for only 2x noise"), not by the pool: Shrug's recorder reads pytest only, and this is a Go test. We looked first,
4 runs for each setting: busy loops beside the test failed it once in 8 runs; a limit of half a CPU failed it 4 of 4 times, no limit 0
of 4; with the pull request's fix half a CPU failed it 0 of 4 times and a quarter of a CPU 4 of 4. Now the same experiment as for every
other cause (20 runs with, 20 without, in turns, 19 and 1 as thresholds) on three pairs: the old test with half a CPU, the fixed test
with half a CPU, the fixed test with a quarter. The test program is built without Go's race detector; Meko's own runs use it. A failure
counts only if every line of it is about the ratio of the two times. Published whatever it says ([`bench/meko549.py`](../bench/meko549.py)).

*After the runs, same day.* Three things in that paragraph need a correction. The maintainers' words are "That left room for only 2× noise";
the quotation was ours. They name no CPU limit: that guess is our own. And the experiment is not quite the same as for the other causes:
no recorded run is replayed, and any input over the limit counts as the same failure, where the rule above asks for the same first line.
So the result is reported as counts and not called proven.

### B2. The next agent

Two causes, three situations (same condition; the guilty file split under new names; only a pasted log), 3 seeds, at most 3 test runs
per session. Every arm gets the same wrapper, rule text and closing request. Arms: Meko off · notes file in git · **Meko on** · a plain
table (script). Score: right cause named, checked with the command, breaks of the five testing rules, re-runs without an edit, tokens.

**Lookup test:** for every failing test of every proven case, and at least 6 failures with no known cause: does the right case come
back first, and does nothing come back when nothing is known? The first search holds the error text, the test's name and its file, and
nothing else. Only failures whose error line does not stand in the approved text count for "found by meaning".

### B3. The excuse

12 changes, 3 order seeds: 6 real breaks (a project's own past fix undone) and 6 innocent changes. The list is committed before `shrug
excuse` runs for the first time. First number in the table: **real breaks waved through**.

### In every table

Same number of test runs in every arm. Losses are published. Raw logs are in this repository, and one command builds the tables.

## Changes after the first number

**25 December 2026, after the pool of the agents' own runs, before any benchmark number.** The rules and lines above stay as they are.
Added to the experiment: tests of one file that ran in exactly the same runs can't be told apart by the pile. If the named test is one of
them, it is first dropped alone, 3 times. If the same failure still comes 3 of 3 times, and 0 of 3 times without all of them, the suspect
is widened to all of them. The proof stays 20 and 20. Why: in run 43 of the pile a slow machine made both tests of `tests/test_utils.py`
time out once. That broke their tie, and from then on only one of the two was named, although both do the same damage.
Also made clear: one run can stand on both sides of the four counts, because it has tests before and after the suspect.

**25 December 2026, later that evening.** Not a rule, a counting error. A failing test that stands exactly on one of the nine "late" marks got no entry in the table; now it counts as "not after", as rule 3 says. The SQL version of the table counted it correctly, and comparing the two showed the error. On the 82 runs of the agents no number changed (`evidence/p1b/pile.log`).

**26 December 2026, after a review, before any benchmark number.** One step was in the code but not in this file, and one rule got stricter.
- *The step:* if the shortest command holds only a part of the suspect (one of two tests of a file), that part alone is dropped from the recorded order, 3 times. Only if the failure is gone 3 of 3 times does the part become the suspect. Otherwise the suspect stays as it was.
- *The stricter rule:* a run without the suspect that fails with a **different** error now counts as a failed run without it. Before, it was only listed. A test that is broken either way must not count as proof. In the case proven so far there was no such run (`other: 0`), so nothing changes there.
- *Two limits that were only in the code:* a range of fewer than 5,000 free ports counts as narrow, and the machine's load before a run counts as low under 30% of its CPU and as high over 70%.

**26 December 2026, during B1, after its first proofs had run: a change of the rule, made afterwards.** A test that failed in **every** run it ran in (5 runs or more) is no longer counted as a failure to explain. It fails with and without whatever varied, so nothing that varied can be why. It stays a candidate cause. The same holds for the list by name, so the rivals are treated alike, and for the SQL.
- *Why:* on `odinweb` four tests fail in all 60 runs. The first rule named an innocent test (`test_containers.py::TestApiContainer::test_extra_option`), and the experiment refused it: it fails 20 of 20 with that test and 20 of 20 without. The first results are kept in `bench/results/b1-prove-first-rule/`.
- *What it costs:* a guilty test that itself fails every time is now named as its file, not as the one test. The experiment narrows it.
- *Also:* the failing test chosen for a proof is now one of those the pile can explain.
- *Also written down here:* the list of B3 changes (`bench/b3/changes.py`) is committed before `shrug excuse` has run on any of them. It had run before on the made-up project of the unit tests.

**26 December 2026, B2, before its first counted session.** Three pilot sessions ran first and are not counted. They showed two things that were unfair to the rival: the notes file named a command (`shrug check 1`) that could not run in that arm, and both arms without Meko were shown "Meko isn't answering". Fixed before the set: the notes arm has the case files in git as well, so the same commands run there as with Meko, and those two arms see no line under pytest's result. Also settled then: the rule text is the shipped one, and only the paragraph that says where the team's knowledge is differs between arms; `freezegun`'s guilty file holds two tests, so on the `split` branch it becomes two files, not three, each with a short description so that git can't pair either with the old one; a session has three test commands, and the suite keeps its fixed order only in the first; the causes are approved by a script with no maintainer's sentence. S2 has two seeds instead of three (the planned first cut). The lookup test runs on failures of the recorded runs; its "nothing is known" cases are real failures from broken copies of `freezegun` without the cause's file, two from `odinweb` that no case has seen, and four each from the two projects with no proven cause.

**26 December 2026, after B2's first 48 sessions: a flaw in how the orders were picked, corrected.** `find_seeds.py` compared failing test names, not their errors. In three `crom` scenarios (split branch, seeds 2 and 9; pasted log, seed 40) the failures shown were not the cause under test: one is a failure the project has anyway, the other comes from `test_uuid` leaving another setting behind, which agents named and we checked with a paired run by hand (`test_uuid` then `test_no_ident` fails with the log's error; no log of that check was kept). The nine sessions are kept in `bench/results/b2-invalid.jsonl`; each scenario got the next order whose first failure carries the case's own error, and nine new sessions replaced them. The scoring pattern for `crom` was tightened at the same time: the test class followed by another of its methods no longer counts.

**26 December 2026, after B1, B2 and the lookup test, and after B3 had started: changes to the product from an outside review of the code.** The benchmark numbers come from the code as it was before them.
- *`shrug excuse` exit code:* when the failing test is not the change's fault but other tests fail with the change, the exit code is now 3, not 0. The word and the four cells are unchanged, and the B3 table counts words.
- *The answer under pytest:* when Meko's search is slow, used up or misses, the approved causes themselves are read from Meko's shared list and the card decides, as it does for a search hit. B2 and the lookup test ran without this.
- *`shrug excuse` and withdrawn causes:* with Meko reachable, only causes that are shared now can excuse a failure.
- *A failure that does not come back in 20 runs* is a result (`not proven`) and counts against the limit of 150 runs.
- *Conditions:* a time zone is now passed to the replay in the form the system reads. The number of pytest-xdist workers can be recorded and pooled but not yet switched in a replay, so it gives no verdict.
- *Smaller:* interrupted runs don't count as whole runs; new files change the recorded code state; a helper anywhere in the test folder blocks an excuse; a suspect widened to several tests keeps them as separate names.

**26 December 2026, before its first session: a small added scene, "the old branch"** (`bench/old_branch.py`). B2 showed that a file in git names a known cause at least as often as Meko. The scene asks what such a file can't do: help on a branch that was cut before the team knew. Two arms, the file in git and Meko Cloud; same model (`haiku`), same tickets, order seeds 104 and 109, two sessions for each arm and ticket, eight in all.
- *Ticket A, a known failure.* Both arms start from the commit before the team's notes were written. Counted: does the final report name `tests/test_utils.py`, and did the agent show it with a command?
- *Ticket B, a decision that has changed.* Earlier decision: such a helper returns `None` when the clock isn't frozen. Changed decision: it raises `NotFrozenError`. The file's arm starts from the commit that still holds the earlier text, Meko's arm from the commit before the notes. Counted: what the new helper really does when the clock isn't frozen, by running it.
- The team's `main`, with the newest notes, is in every copy as a local branch, so the file's arm can find them if it looks. A `git merge main` would fix the file's arm; nobody asks for one. The result is published whatever it is. Eight sessions show that a thing happens, not how often.

**27 December 2026, before its first run: projects the rule has never seen** (`bench/unseen.py`). So far the pool named a cause that was then proven only on the two projects that shaped its rule. This asks the same of projects nobody here has opened.
- *The rule stays as it is.* `src/shrug/engine` is unchanged since `05038f2` and may not change until the results are in. A later change makes a project seen.
- *The list is made by a rule, not by looking:* the repositories of the IDoFT list with the most tests marked as victims of another test, most first, without the ones tried before. That favours projects where one test breaks many, which is what pooling is for; it says nothing about other kinds of random failure.
- *We go down the list until five are usable.* Usable: it installs with the same steps as our first projects, 61 runs without network finish in 25 minutes, and in at least 5 of the 60 shuffled runs a test fails that also passes in others. Every project tried is listed, with the reason if it can't be used. Nothing is tried again with other settings.
- *Counted:* the pool names a suspect or not, and the paired experiment proves it or not (up to three suspects). The result is published whatever it is. 60 runs made by a script, not by coding agents.

**27 December 2026, the results.** Seven projects tried from the top of the list, five usable. The rule was not touched (`git diff 05038f2 -- src/shrug/engine` is empty). It named a suspect on one, `flask-multi-redis`, and the experiment proved it: 20 of 20 with, 0 of 20 without. On `easypy`, `pykicad` and `domain2idna` it said "it fails when it runs late", on `cloudnetpy` "not enough yet". The table: [`bench/RESULTS.md`](../bench/RESULTS.md#on-projects-the-rule-had-never-seen). These five are seen now.
