# Nearest tools, and the exact difference

Flaky tests are an old problem with good tools. Read on 26 December 2026 from the pages linked below; products change, so follow the link. None of the hosted products was run by us.

| Tool | What it does, by its own page | Where it looks | The difference from Shrug |
|---|---|---|---|
| [Datadog Flaky Test Management](https://docs.datadoghq.com/tests/flaky_management/) | tracks flaky tests, quarantines or disables them, gives each a root cause category; [Bits Code](https://docs.datadoghq.com/bits_ai/bits_code.md) writes code changes | CI test runs | Shrug reads the runs agents make before CI, and names a particular file or test that it then proves by running with and without it |
| [Trunk Flaky Tests](https://docs.trunk.io/flaky-tests) | detects flaky tests from uploaded results, quarantines them; has an [MCP server](https://docs.trunk.io/flaky-tests/reference/mcp-reference.md) for coding agents | uploaded test results | Trunk hands agents flaky-test context. Shrug hands them a cause that a paired experiment proved and somebody approved |
| [CircleCI Chunk](https://chunk.ai/) | an agent that can take a failed job's context, with [fixing flaky tests](https://circleci.com/changelog/chunk/) as a scheduled task; it also validates an agent's local changes before CI | CI jobs, and local code before CI | Chunk validates one change; Shrug keeps what many agents' runs say about a cause, and proves it |
| [Atlassian, agentic pipelines](https://www.atlassian.com/blog/bitbucket/agentic-pipelines-now-supports-claude-code) | an agent reads a flaky test's history, reproduces it, hypothesizes a likely root cause, fixes and verifies | pipeline history and re-runs | its cause is a model's hypothesis; Shrug shares one only after 20 runs with it and 20 without |
| [detect-test-pollution](https://github.com/asottile/detect-test-pollution) | finds the test that makes another one fail, by bisecting | local re-runs, once somebody points it at a failing test | narrow and good. It named the proven cause in 6 of 22 tries on `freezegun` and in 12 of 36 on `crom`, where Shrug's pool named nothing ([table](../bench/RESULTS.md#b1-the-rivals-that-need-somebody-to-decide-to-look)). Shrug starts from runs nobody made for this |
| [pytest-randomly](https://github.com/pytest-dev/pytest-randomly) | shuffles the test order and can repeat it | one local run | shows that order matters; does not say which test |
| [pytest-rerunfailures](https://github.com/pytest-dev/pytest-rerunfailures) | re-runs a failing test until it passes or gives up | one local run | hides the failure from whoever reads the result; Shrug still records the first attempt |
| [iDFlakies](https://github.com/UT-SE-Research/iDFlakies) | detects and classifies flaky tests by running a suite many times | Java projects, repeated local rounds | a tool somebody runs on purpose, for Java |
| A notes file in git | whatever somebody wrote down | the branch you are on | it did at least as well as Meko at getting a cause named where it was up to date, and failed on a branch cut before it was written ([measured](../bench/RESULTS.md#the-old-branch-a-file-in-git-is-as-old-as-its-branch)) |

**What Shrug does not do:** it does not quarantine, open pull requests, watch CI, or support anything but pytest. A team with one of the CI products above can keep it.
