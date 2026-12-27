# Evidence: the page and the slides

Checked on the live page, https://shrug.edycu.dev, on 27 December 2026 (Vietnam time).

| File | What it shows |
|---|---|
| [`rerun-live.log`](rerun-live.log) | five visits in a fresh browser each: the test passes alone and fails after the other one, 5 of 5. No page scrolls sideways between 320 and 2560 pixels |
| [`check_live.py`](check_live.py) | the script that wrote it |
| [`e2e-live.log`](e2e-live.log) | the 30 browser tests of [`web/e2e/`](../../web/e2e/site.e2e.ts) against the live page, with an accessibility check (axe) of each page |

**Speed.** Lighthouse 12.8 with its phone profile (slow network, slow processor), the median of three runs for each page:

| Page | Performance | Accessibility | Best practices | SEO | Largest paint | Blocking time | Layout shift |
|---|---|---|---|---|---|---|---|
| `/` | 98 | 100 | 100 | 100 | 2124 ms | 89 ms | 0 |
| `/numbers` | 100 | 100 | 100 | 100 | 1902 ms | 15 ms | 0 |
| `/case/1` | 100 | 100 | 100 | 100 | 1674 ms | 12 ms | 0 |
| `/deck.html` | 100 | 100 | 100 | 100 | 1446 ms | 0 ms | 0.002 |

Before this version the front page scored 74, with 1007 ms of blocking time: all 417 pointing figures turned at once when the page opened, also those outside a phone's screen. Now only the visible ones turn there.

**Seen once, not solved:** the run in the browser fetches Python from a public server (cdn.jsdelivr.net). When three browsers and other jobs ran at the same moment, that download once took longer than 60 seconds. The page then says so and shows the command for your own terminal.
