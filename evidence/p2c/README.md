# Evidence: the film `docs/broll.gif`

The film shows the live page, https://shrug.edycu.dev. It is 19.6 seconds long and silent. What was added or changed in time is listed below.

**The two runs are real.** They were made on that page, one after the other, on 27 December 2026 (UTC+7): one test alone, then the same test after one other test. [`broll-run.log`](broll-run.log) has the start and the length of each, pytest's exit code and what the page said. The seconds, the terminal lines and "42 years" in the film come from that recording.

**The two times.** pytest reports 1326499197.82 seconds, or 15352 days, which is 42 years (15352 / 365.25 = 42.03). `test_min_and_max` sets the clock to 14 January 2012 for its own checks. After the other test has reloaded the library it fails before it can put the clock back. The library gives a frozen clock back as seconds since 1970, pytest's stopwatch reads it at the end, and 2012 is 42 years after 1970. The page measured 2.8 seconds for the same run, with loading Python.

**What the map shows.** The page's own map and its own replay at its own speed: 82 recorded runs from 12 agent sessions, 464 failed tests, 417 of them after `tests/test_utils.py` ([`picture-numbers.log`](../p2a/picture-numbers.log)). At run 12 the pile names a suspect and the arms turn. 11 of those 12 runs are from one busy agent and the other had no failure, so all 97 figures that turn then are that agent's. The map is drawn from a copy read back from Meko Cloud on 25 December ([`pile.jsonl`](../p1b/pile.jsonl)), not from a live call. The agents' tests ran in shuffled order; in its own order the suite passes.

**What the red pump means.** Proven, for one failing test, `test_min_and_max`: it fails in 20 of 20 runs when `test_should_skip_non_cpython` from that file runs right before it, and in 0 of 20 when it runs alone ([`prove-1.log`](../p1b/logs/prove-1.log)). The approval was given by a script and is marked "simulated".

**What was edited**

- The page was filmed frame by frame on a stepped clock, not as a screen video. The messages of the page's Python worker, recorded during the two runs, were played back to it, so the page draws its own states.
- The two waits (3.6 and 2.8 seconds) are sped up 6 times, and a label says so while they run.
- Added: that label, the pointer with its ring, the camera (it only crops and scales), and a fade through plain paper back to the first picture at the end.
- The black block "Now you are the next agent" is what the page read from Meko Cloud while it was filmed; the time of that read stands in it.
- Scrolling is ours: the film stops at six places of the page and skips the rest.

**Press it yourself:** the two buttons at the top of the page do the same in your browser. The seconds pytest reports differ a little from run to run.
