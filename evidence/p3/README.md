# Hardening: what was run, and what it found

Everything here is from commit `2818ac9` (26 and 27 December 2026), except `rerun-3engines.log` and `lighthouse.txt`, taken on the live page before the last two commits, neither of which touched `web/`. No Meko key was set for the shuffled runs, so nothing was sent from them.

| File | What it is | Result |
|---|---|---|
| [`shuffled.tsv`](shuffled.tsv) | our own suite in 50 shuffled file orders, under `shrug run --shuffle`, seed, exit code and pytest's last line | 50 of 50 passed (215 passed, 8 skipped in each); six copies side by side on one busy Mac, Python 3.12 |
| [`ci_local.log`](ci_local.log) | `scripts/ci_local.sh`: format, lint, types and tests in containers, then the web page | Python 3.10, 3.12, 3.14 and web pass |
| [`yugabyte.log`](yugabyte.log) | the steps of the CI database job, run by hand | 8 of 8 passed on YugabyteDB in a container |
| [`audit.log`](audit.log) | pip-audit (twice, for the oldest Python too), pnpm audit, gitleaks over the history | no known vulnerabilities, no leaks |
| [`e2e.log`](e2e.log) | browser tests against https://shrug.edycu.dev, in Chromium (one path shortened) | 17 of 17 passed |
| [`rerun-3engines.log`](rerun-3engines.log) | the re-run on the live page in Chromium, Firefox and WebKit | 15 of 15 |
| [`lighthouse.txt`](lighthouse.txt) | Lighthouse scores of the live page, mobile and desktop | accessibility, best practices, SEO 100; performance 96 to 100 |

**CodeQL**, run by hand with CLI 2.27.7 and the suite the repository's config asks for (`security-and-quality`, `evidence/` left out): 0 results, 129 Python queries over 74 files and 114 JavaScript queries over 23 files.

## What the shuffled runs found

Earlier rounds did not pass. Each failure was fixed and the 50 runs were started again from the beginning.

| Seen | Cause | Fix |
|---|---|---|
| `shrug run --shuffle` shuffled a pytest that one of our tests started | **ours, in the product:** the option leaked into child processes | `20bf324` |
| seed 35, then seed 11: one conversation too many | the tests: a late background sender reached a stand-in server shared with the next test | `a621693` (not enough), `54699a5` |
| seed 40: a decision filed under the wrong agent | **ours, in the product:** a record sent later was filed under the sender, not its maker | `a7568c6` |
| the Ctrl-C test failed in a background job | the test: the signal is ignored there | `b975f8c` |

## Not run

GitHub's own runners: every hosted job is skipped while the repository is private, so the workflows, among them the weekly one with the 50 runs, have not been seen running there. Safari (WebKit only).
