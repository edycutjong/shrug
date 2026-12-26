# Evidence: the film `docs/broll.gif`

The film is made from the live page, https://shrug.edycu.dev. It is 12 seconds long and silent. What was added or left out is listed below.

**What was recorded.** Four real runs on that page, one after the other, on 26 December 2026: three times one test alone, then the same test after one other test. [`broll-run.log`](broll-run.log) has the time of every press and every result, pytest's own last line for each run, and the text in the terminal at the end. The numbers in the terminal come from that recording.

**What the map shows.** The page's own replay, at its own speed: 82 recorded runs from 12 agent sessions, 464 test failures. 417 of the 464 came after `tests/test_utils.py` and point at it; 47 did not and keep shrugging ([`picture-numbers.log`](../p2a/picture-numbers.log)). At run 12 the pile names a suspect and the hands turn. 11 of those 12 runs are from one busy agent and the other had no failure, so all 97 figures that turn then are that agent's, and all 97 had come after the file. "Each failure alone: a shrug" is what the map does until then: no suspect is named. The agents didn't name it either: seven sessions met a failure and finished, and none named the cause ([`../p1b/README.md`](../p1b/README.md)). "Pooled in Meko": the runs are stored in Meko Cloud. The map is drawn from a copy read back from there on 25 December ([`pile.jsonl`](../p1b/pile.jsonl)), not from a live call.

**What the red pump means.** Proven, for one failing test, `test_min_and_max`: it fails in 20 of 20 runs when `test_should_skip_non_cpython` from that file runs right before it, and in 0 of 20 when it runs alone ([`prove-1.log`](../p1b/logs/prove-1.log)).

**The two times.** pytest reports 1326499197.85 seconds, or 15352 days, which is 42 years (15352 / 365.25 = 42.03). `test_min_and_max` sets the clock to 14 January 2012 for its own checks. After the other test has reloaded the library it fails before it can put the clock back, and pytest reads that clock at the end. The page measured 2.8 seconds for the same run, with loading Python.

**What was edited**

- The waits for the four runs (2.7 to 3.3 seconds each) are sped up 6 times, and the film says so. The pauses between the runs are shortened.
- Added: the header with the name, a line on what Shrug does and the address, two lines of captions, the labels for the speed and the run number, the pointer with its ring, the look of a button under the pointer or pressed, and the marks on the terminal (white behind PASSED and under the two times, red behind FAILED and under the other test).
- Left out: the rest of the page. The film shows only the drawing of the map (not the slider, the status line and the key under it) and the section "Run it" down to its terminal. Before the camera returns to the map, the slider is set back to run 1, out of view.
- The camera is ours. It pulls back as the three passes add up, moves in on the failed run, on pytest's last line and on the middle of the map, and pulls back to the whole map. Lines and figures are sometimes cut at the edges.
- The recorded states of the terminal were put back into the live page, laid out 760 pixels wide, and filmed frame by frame. It is not a screen video of the moment of the runs. During the two camera flights, half a second each, the camera moves over a still picture of the page, with motion blur.

**Press it yourself:** the two buttons under "Run it" on the page do the same in your browser. The seconds pytest reports differ a little from run to run.
