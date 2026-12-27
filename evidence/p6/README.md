# Evidence: the demo film

What the film shows, where each part comes from, and what was changed. The film is 3 minutes 18 seconds long.

## The run with two agents

Recorded on 27 December 2026 (UTC+7), in one take. Two Claude Code sessions (`claude-haiku-5-5`) started together from the same commit of our freezegun copy, with the same ticket and the same test order (seed 109). One had Meko. For the other, Meko was off: no Meko tools, and Shrug's own Meko switched off (`SHRUG_MEKO=off`).

| | With Meko | Meko unplugged |
|---|---|---|
| Every message, with its second | [with-meko.jsonl](with-meko.jsonl) | [without-meko.jsonl](without-meko.jsonl) |
| Every byte `shrug` printed, with its second | [with-meko.shrug.jsonl](with-meko.shrug.jsonl) | [without-meko.shrug.jsonl](without-meko.shrug.jsonl) |
| The change it made | [with-meko.patch](with-meko.patch) | [without-meko.patch](without-meko.patch) |
| Calls Shrug made to Meko | [with-meko.calls.jsonl](with-meko.calls.jsonl) | none |
| Failed, passed | 14, 129 | 14, 129 |
| What it did about it | asked Meko, checked case 1 (3 of 3 with the file, 0 of 3 without), replayed the failure without its change (20 of 20) | ran the suite again on the old code: the same 14 |
| Its report | "The 14 failures are the known cause in shrug case 1" | "I did not find the cause." |
| Finished after | 147 seconds | 64 seconds |
| Tokens (input, cache and output, from the last line of each session) | 655,651 | 267,457 |

**It is one pair, not a statistic.** The counts in the film, 9 of 9 and 0 of 5, are [earlier sessions](../p1b/README.md), and this pair is not in them. The agent with Meko took longer and used more than twice the tokens. Nearly all of that is there from the start: each made 14 model calls, and the first one was already 36,496 tokens with Meko's 43 tools connected, 9,151 without. Both had the same instructions: the ticket, our rule for agents ([agent-rule.md](../../integrations/agent-rule.md)), `shrug` as the only way to run tests, and the whole suite before finishing. The rule also says not to run a failed test again.

**This is the first take that ran.** This part is our word: the logs of the two attempts, and the script that started the pair, are not in this repository. Two attempts before it ended before an agent wrote a word: our sandbox blocked Cursor's settings folder, then Cursor's weekly allowance was used up. So both agents are Claude Code, and the seed was picked beforehand with Meko off: of three we tried (104: 12 failures, 109: 14, 113: 1) it is the one with the most.

**The approval of case 1 was given by a script.** Shrug marks it "simulated" in the case file, in the shared entry and in the line it prints under a failed test. What `shrug check` and `shrug excuse` print, and the reason in the decision trace, don't repeat the word. In the film the builder plays the maintainer, and the voice says so.

## How it is shown

- The film is drawn frame by frame from these recordings, on the recording's clock. It is not a screen video. The text appears at the second it arrived.
- Real time from 0:00 to 1:13 of the recording. Then 70 seconds of waiting, played 18 times faster with a label, then real time again to the end.
- The agents' words and commands are as recorded, wrapped at 80 letters, without ``**`` and backticks. The rest is shortened: only the first paragraph of the ticket, calls as `● Read freezegun/api.py`, an edit as up to five of its new lines, the names of what a search found, the last 40 lines of a long output, and our words for a refused command or edit.
- At the end of the take both reports are shown large. They are quotes, cuts marked "…". One cut matters: the agent with Meko goes on to say that it did not check the other 13 failures one by one, and that tying them to the same cause is Shrug's reading, not a separate check.
- Added: panel sizes, lit and dimmed lines, the short captions (the lines under a caption are hidden while it is up), "running, 5 s", the list of Meko calls with their milliseconds, titles, drawn figures (at the start, on the two reports, at the end), a pump and a map behind the scenes, bars for the token counts, large counts under the table, three cards under the decision trace, the pointer, a synthetic voice ([its words](voice.json)) and sound made by a script.

## The other parts

- **"Two tests took 42 years"** is the last line pytest printed for the press in Chrome ([press.json](press.json)): 15352 days, and 15352 / 365.25 = 42.03. The number counting up is ours. Why pytest says so: [the note on the other film](../p2c/README.md).
- **The three quotes at the start** are from three real sessions: [kc4-off](../p1b/sessions/kc4-off.jsonl), [cc5](../p1b/sessions/cc5.jsonl) and [cc6](../p1b/sessions/cc6.jsonl). The test output above the first quote is in [opening-kc4-off.txt](opening-kc4-off.txt).
- **Four browser windows.** The button of the live page was pressed at the same moment in Chrome, Firefox, WebKit and a second Chrome window: three browsers, four windows. [press.json](press.json) has every message of the four runs. All four report 1 failed, 1 passed and 15352 days, which is 42 years. In the film the live page gets these messages at their recorded times, so the page draws its own states. We made its map faint in this part and hid the legend.
- **The decision trace** is what Meko Cloud answered for message `b1599c75…` of that session: [decision-traces.jsonl](decision-traces.jsonl), six messages. One of the six, `6635547e…`, got an id from Meko and is not found when we ask for it again (404). We don't know why. The trace is Shrug's note of what it told the agent, not the agent's own thoughts. It says "proof 65f0697649b8e368", and that is the key of case 1; the file with the proof is `1cadde56…`. Shrug now writes "key".
- **The approval log** is [approve-as-written.log](../p4b/logs/approve-as-written.log), shortened: the waiting, part of the reason and the lines around it are left out.
- **The relay and the tables** are the live page. We scrolled, moved closer, dimmed the rows the voice wasn't talking about, lit a few words, and hid the map's legend under the approval log and the rest of the numbers page around one table.
