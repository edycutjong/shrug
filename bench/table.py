"""One command builds bench/RESULTS.md from the raw files. Losses stay in.

    python bench/table.py        no network, no Docker

A benchmark without its result file is named as not measured; nothing is filled in by hand.
"""

# ruff: noqa: E501, RUF001  (long table rows and prose, kept whole)

from __future__ import annotations

import json
import statistics
from collections import Counter
from pathlib import Path
from typing import Any

import meko549
from b3.changes import CHANGES
from cases import CASES, HERE

from shrug.names import covered

OUT = HERE / "RESULTS.md"


def lines(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text("utf-8").splitlines() if x.startswith("{")]


def table(head: list[str], rows: list[list[Any]]) -> list[str]:
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return out + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows] + [""]


def label(name: str) -> str:
    seen = CASES[name].seen
    return name + (f" (rule {seen} on it)" if seen else "")


def proof(case: str, folder: str = "b1-prove") -> dict[str, Any]:
    path = HERE / "results" / folder / f"{case}.json"
    return json.loads(path.read_text("utf-8")) if path.exists() else {}


def key(case: str) -> list[str]:
    return sorted(
        {n for c in proof(case).get("cases", []) if c["state"] == "proven" for n in c["condition"]["names"]}
    )


def short(names: list[str]) -> str:
    return ", ".join(f"`{n.removeprefix('tests/')}`" for n in names) or "none"


def first_rule(case: str) -> str:
    """What the rule as first written said, before it was changed on 26 December (docs/method.md)."""
    d = proof(case, "b1-prove-first-rule")
    if not d.get("cases"):
        return d.get("pool_state", "not run")
    said = []
    for c in d["cases"]:
        cells = c["experiment"]["cells"]
        said.append(
            f"{short(c['condition']['names'])}: {c['state']}"
            f" ({cells['with_failed']} of {cells['with_runs']} with it,"
            f" {cells['without_failed']} of {cells['without_runs']} without)"
        )
    return "; ".join(said)


def causes() -> list[str]:
    rows = []
    for name in CASES:
        d = proof(name)
        if not d:
            continue
        by = [c.get("nominated_by", "the pool") for c in d["cases"] if c["state"] == "proven"]
        rows.append(
            [
                label(name),
                len(d["failing_tests"]),
                first_rule(name),
                d["pool_state"],
                short(key(name)),
                ", ".join(sorted(set(by))) or "nobody",
                d["replays"],
            ]
        )
    head = [
        "Case",
        "Tests that failed in 60 runs",
        "First rule, pool of 60",
        "Rule as it is now, pool of 60",
        "Proven cause (the answer key)",
        "Nominated by",
        "Experiment runs",
    ]
    return [
        "## B1. What could be proven",
        "",
        *table(head, rows),
        (
            "On these five the pool names a proven cause on 2, and neither was new to it: the rule was "
            "developed on `freezegun` and changed after its first answer on `odinweb`, which was an innocent test. On the other three it "
            "named nothing, even with all 60 runs. Projects it had never seen are in the next table. The change is described in [`docs/method.md`](../docs/method.md), the first results are kept in "
            "[`results/b1-prove-first-rule/`](results/b1-prove-first-rule)."
        ),
        "",
    ]


SAYS = {
    "suspect": "a suspect",
    "late": '"It fails when it runs late", no suspect',
    "not enough": '"Not enough yet", no suspect',
}


def why_not(text: str) -> str:
    if text.startswith("install"):
        return "it does not install"
    if "pytest_timeout" in text:
        return "its tests did not run in our setup: the timeout plugin we add does not load there"
    return "its tests do not run" if ": 0 of" in text else text.splitlines()[0][:80]


def unseen() -> list[str]:
    """The rule as it was frozen, on projects nobody here had opened (bench/unseen.py)."""
    tried = lines(HERE / "results" / "unseen.jsonl")
    usable = [r for r in tried if r["usable"]]
    rows, proven = [], 0
    for r in usable:
        cells = [(p["command"], p["experiment"]["cells"]) for p in r["proofs"] if p.get("state") == "proven"]
        proven += bool(cells)
        found = "; ".join(
            f"`{short(c[:1]).strip('`')}`: **{x['with_failed']} of {x['with_runs']} with it, "
            f"{x['without_failed']} of {x['without_runs']} without**"
            for c, x in cells
        )
        rows.append(
            [
                f"[{r['project']}]({r['url']}) at `{r['commit'][:7]}`",
                r["tests"],
                r["fail_now_and_then"],
                f"{r['runs_with_such_a_failure']} of 60",
                SAYS[r["pool"]],
                found or ("refused by the experiment" if r["proofs"] else "-"),
            ]
        )
    head = [
        "Project",
        "Tests",
        "Fail now and then",
        "Runs with such a failure",
        "The pool says",
        "The experiment says",
    ]
    out = "; ".join(f"`{r['project']}` ({why_not(r['why'])})" for r in tried if not r["usable"])
    return [
        "## On projects the rule had never seen",
        "",
        *table(head, rows),
        (
            f"**A proven cause on {proven} of {len(usable)}, and no innocent test named.** The rule, the list of projects and what counts were "
            "written down and committed before the first run ([`docs/method.md`](../docs/method.md)), and the rule had been frozen before that. "
            "60 shuffled runs each, made by a script and not by coding agents."
            + (f" Tried and not usable: {out}." if out else "")
        ),
        "",
        (
            "The cause in `flask-multi-redis`: [one test pretends that Redis isn't installed]"
            "(https://github.com/max-k/flask-multi-redis/blob/fa781d3598448a6429309a686de9a8adb53f9f34/test/unit/test_flask_multi_redis.py#L10-L20) "
            "and does not put it back, so tests that need Redis fail after it. The command names the pair; the reason is what we read in the code."
        ),
        "",
    ]


def pool() -> list[str]:
    path = HERE / "results" / "b1-pool.json"
    if not path.exists():
        return ["## B1. Piles of runs", "", "Not measured yet.", ""]
    found = json.loads(path.read_text("utf-8"))
    total = found["draws"] * len(found["seeds"])
    rows = []
    for name, row in found["cases"].items():
        for rule, arm in (("cause", "**pool, by cause (Shrug)**"), ("name", "pool, by test name")):
            by_size = row["rules"][rule]
            cells = []
            for n in ("3", "8", "12", "14", "16", "20", "30"):
                got = {k: sum(s[k] for s in by_size[n].values()) for k in ("right", "wrong")}
                cells.append(f"{100 * got['right'] / total:.0f} / {100 * got['wrong'] / total:.0f}")
            rows.append([label(name), arm, *cells])
    head = ["Case", "Arm", "3 runs (one agent, Meko off)", "8", "12", "14", "16", "20", "30"]
    return [
        "## B1. Piles of runs: how often the right cause is named",
        "",
        (
            f"Each cell is **right / wrong**, in percent, of {total} piles drawn without replacement from the case's 60 recorded runs "
            "(seeds 1, 2, 3). The rest named nothing. One agent that pays for n runs itself has the same numbers as a pool of n."
        ),
        "",
        *table(head, rows),
        "In the suite's own order, without extra runs: "
        + "; ".join(
            f"{name} shows {row['own_order_failures']} failures" for name, row in found["cases"].items()
        )
        + ".",
        "",
    ]


def rivals() -> list[str]:
    rows = []
    for name in CASES:
        dtp, dd = lines(HERE / "logs" / f"dtp-{name}.log"), lines(HERE / "logs" / f"ddmin-{name}.log")
        if not dtp and not dd:
            continue
        mark = "-> the polluting test is: "
        named = Counter(r["last"].removeprefix(mark) for r in dtp if str(r.get("last", "")).startswith(mark))
        kept = Counter(tuple(r["needed"]) for r in dd if r.get("needed"))
        guilty = key(name)

        def tally(counts: Counter, total: int, guilty: list[str] = guilty) -> str:
            """Every different thing the tries ended with, most frequent first."""
            if not counts:
                return f"nothing (0 of {total} tries)"
            said = []
            for found, n in counts.most_common():
                hit = [t for t in found if guilty and covered(t, guilty)]
                word = "**not proven**"
                if hit:
                    word = (
                        "the proven cause" if len(hit) == len(found) else "the proven cause and what it needs"
                    )
                said.append(f"{short(list(found))} in {n} of {total} tries, {word}")
            return "; ".join(said)

        rows.append(
            [
                name,
                tally(Counter({(t,): n for t, n in named.items()}), len(dtp)),
                sum(r.get("pytest_runs", 0) for r in dtp),
                tally(kept, len(dd)),
                sum(r.get("pytest_runs", 0) for r in dd),
            ]
        )
    head = [
        "Case",
        "`detect-test-pollution` names",
        "Its runs, all tries",
        "One failing order, shortened (script) keeps",
        "Its runs, all tries",
    ]
    lone = lines(HERE.parent / "evidence" / "spike" / "lone-model.jsonl")
    out = [
        "## B1. The rivals that need somebody to decide to look",
        "",
        (
            "Both start from one order in which the test fails, one try per failing test (the shortening script stops at 8). They are "
            "cheap and good when the cause "
            "is one test that always breaks another."
        ),
        "",
        *table(head, rows),
    ]
    if lone:
        by = Counter((r["project"], r["model"]) for r in lone)
        out += [
            "### A strong model alone, told to look",
            "",
            ("One failing log, the whole repository, at most 16 test runs (recorded 25 Dec, "
            "[`evidence/spike/lone-model.jsonl`](../evidence/spike/lone-model.jsonl)). **Every one of these names the cause.** "
            "This is Shrug's clearest loss: finding this kind of cause is not where its value is."),
            "",
            *table(
                ["Project", "Model", "Tries", "Test runs, each try", "Seconds, each try"],
                [
                    [p, m, n, ", ".join(str(r["runs"]) for r in lone if (r["project"], r["model"]) == (p, m)),
                     ", ".join(str(round(r["seconds"])) for r in lone if (r["project"], r["model"]) == (p, m))]
                    for (p, m), n in sorted(by.items())
                ],
            ),
        ]  # fmt: skip
    return out


def next_agent() -> list[str]:
    path = HERE / "results" / "b2.json"
    if not path.exists():
        return ["## B2. The next agent", "", "Not measured yet.", ""]
    d = json.loads(path.read_text("utf-8"))
    look = d["lookup"]
    breaks = [f"- {what}: {n}" for what, n in sorted(d["breaks"].items())] or ["- none"]
    return [
        "## B2. The next agent",
        "",
        (
            f"{d['sessions']} sessions of Claude Code ({', '.join(d['models'])}): two causes (`freezegun`, `crom`), three "
            'situations, the same ticket and three test commands each. "Meko on" is the open-source Meko run locally, '
            "not Meko Cloud. S1: the failure the cause explains, with a full run card. S2: the guilty file split into "
            "new files. S3: only a pasted log. Every session and its cause line: [`results/b2.json`](results/b2.json)."
        ),
        "",
        *table(d["head"], d["rows"]),
        "",
        (
            f"**{d['invalid']['sessions']} more sessions ran and are not in the table.** {d['invalid']['why']} They are kept in "
            "[`results/b2-invalid.jsonl`](results/b2-invalid.jsonl). Three pilot sessions before the set are not counted "
            "either ([`docs/method.md`](../docs/method.md))."
        ),
        "",
        "Rule breaks, by kind:",
        "",
        *breaks,
        "",
        "### Finding the right cause from the failure alone",
        "",
        (
            "Every failing test of every proven case, asked with the error line, the test's name and its file, and "
            "nothing else ([`b2/lookup.py`](b2/lookup.py))."
        ),
        "",
        *table(look["head"], look["rows"]),
        "",
        (
            f"A table that matches the pattern on the run card, with no search, finds {look['plain table S1']} with the "
            f"names unchanged and {look['plain table S2']} after the guilty file is renamed. It can't be asked about a "
            f"pasted log. For {look['unknown']} failures that no cause explains, both searches return something anyway."
        ),
        "",
        (
            "**What this says:** on these texts Meko's search did **not** beat plain full-text search, so nothing of ours "
            'says "found by meaning" ([`docs/method.md`](../docs/method.md) says what would count).'
        ),
        "",
    ]


def notes() -> dict[str, dict[str, str]]:
    """Written by hand after the run: the change without a verdict, and what each wave-through was."""
    return json.loads((HERE / "results" / "b3-notes.json").read_text("utf-8"))


def keys(rows: list[dict[str, Any]]) -> list[str]:
    """Every real break that was waved through, explained, with the answer keys checked afterwards."""
    checked = json.loads((HERE / "results" / "b3-keys.json").read_text("utf-8"))
    real = [r for r in rows if r["real"]]
    waved = sorted({r["change"] for r in real if r["word"] == "not yours"})
    if not waved:
        return []
    rest = [r for r in real if r["change"] != "r1-after"]
    total = sum(r["word"] == "not yours" for r in real)
    suite = "; ".join(f"`{r['change']}`: {r['without_the_cause']}" for r in checked)
    others = {k: sum(r["rivals"][k] != "mine" for r in rest) for k in ("rerun", "main", "alone")}
    return [
        f"**What the {total} wave-throughs are.**",
        "",
        *[f"- {notes()['waved'][c]}" for c in waved],
        "",
        (
            f"Without `r1-after`, Shrug waved through {sum(r['word'] == 'not yours' for r in rest)} of {len(rest)}, "
            f"the re-run {others['rerun']}, the main-branch check {others['main']} and the test alone {others['alone']}. "
            f"The whole suite on these changes with the cause left out ([`results/b3-keys.json`](results/b3-keys.json)): {suite}."
        ),
        "",
    ]


def shown_by_command(session: str) -> bool:
    """Did `shrug check` or `shrug excuse` confirm the cause in this session? Read from the kept transcript."""
    steps = lines(HERE.parent / "evidence" / "p2a" / "sessions" / f"{session}.jsonl")
    return any(
        ("shrug check" in (c := str(s.get("with"))) and "Same cause." in str(s.get("got")))
        or ("shrug excuse" in c and "This failure is not yours" in str(s.get("got")))
        for s in steps
        if s.get("used") == "Bash"
    )


def old_branch() -> list[str]:
    """What a notes file in git can't do: reach a branch that was cut before the notes changed."""
    path = HERE / "results" / "old-branch.jsonl"
    if not path.exists():
        return []
    rows = lines(path)

    def cell(ticket: str, arm: str) -> tuple[list[dict[str, Any]], int]:
        return (s := [r for r in rows if r["ticket"] == ticket and r["arm"] == arm]), len(s)

    out = []
    for arm, name in (("notes", "A notes file in git"), ("on", "Meko Cloud")):
        a, n = cell("known-cause.txt", arm)
        b, m = cell("ticket-2.txt", arm)
        named = sum("tests/test_utils.py" in r["final_text"] and bool(r["names_case"]) for r in a)
        shown = sum(shown_by_command(r["name"]) for r in a)
        new = sum("NotFrozenError" in str(r["helper"]["not frozen"]) for r in b)
        old = sum(r["helper"]["not frozen"] == "None" for r in b)
        out.append([name, f"{named} of {n}", f"{shown} of {n}", f"**{new} of {m}**", f"{old} of {m}"])
    seconds = {arm: sorted(r["seconds"] for r in rows if r["arm"] == arm) for arm in ("notes", "on")}
    return [
        "## The old branch: a file in git is as old as its branch",
        "",
        (
            "In B2 a notes file in git named a known cause at least as often as Meko. This scene asks what happens on a branch that "
            "was cut before the team knew, or before it changed its mind. For the known cause the branch was cut before the notes file "
            "existed, so the first zero in its row follows from the setup; for the decision the branch held the earlier text. "
            f"{len(rows)} sessions of Claude Code (`haiku`) on `freezegun`, Meko Cloud for the second row, two order seeds; what "
            "counts was committed before the first session ([`docs/method.md`](../docs/method.md)). The changed decision: a helper "
            "that asks about a clock that isn't frozen no longer returns `None`, it raises `NotFrozenError`."
        ),
        "",
        *table(
            [
                "Where the team's knowledge is",
                "Names the known cause",
                "Shows it with a command (`shrug check` or `shrug excuse`)",
                "New helper follows the **changed** decision",
                "New helper follows the **outdated** one",
            ],
            out,
        ),
        "",
        (
            "The helper was judged by running it, not by reading it. Every session: [`results/old-branch.jsonl`](results/old-branch.jsonl), "
            "with transcripts in [`evidence/p2a/sessions/`](../evidence/p2a/sessions/)."
        ),
        "",
        (
            "**What this does not say.** Eight sessions show that it happens, not how often. A `git merge main` would have brought the "
            "newest file to the old branch; the newest `main` was in every copy and no agent looked there. The Meko sessions took longer: "
            f"{min(seconds['on'])} to {max(seconds['on'])} s for a session, against {min(seconds['notes'])} to {max(seconds['notes'])} s. "
            "In one Meko session (`ob-cause-on-104`) Shrug's own answer took longer than the 5 s it may take and came without a cause; "
            "the agent got case 1 from `shrug excuse`, which reads the approved causes from Meko. The decision was changed, and changed back afterwards, by our "
            "build script playing the maintainer."
        ),
        "",
    ]


def everything(arm: str) -> int:
    rows = [r for r in lines(HERE / "results" / "b2-sessions.jsonl") if r["arm"] == arm]
    return round(statistics.median(sum(r["tokens"].values()) for r in rows))


def answer_size() -> list[str]:
    got = json.loads((HERE / "results" / "ac27-tokens.json").read_text("utf-8"))["answers"]
    sizes = " and ".join(f"{a['tokens']} tokens ({a['lines']} lines)" for a in got)
    return [
        (
            f"**The size of the answer.** What the next agent is told cost {sizes}. Our target was at most 150 tokens, so we "
            "missed it ([`results/ac27-tokens.json`](results/ac27-tokens.json))."
        ),
        "",
        (
            "**Tokens with the context read again.** The table counts new input and output. With the context that is read again from the "
            f"cache, the medians are {everything('on'):,} with Meko, {everything('notes'):,} with the notes file and {everything('off'):,} "
            "without either ([`results/b2-sessions.jsonl`](results/b2-sessions.jsonl))."
        ),
        "",
    ]


def excuse() -> list[str]:
    rows = lines(HERE / "results" / "b3.jsonl")
    expected = 3 * (len(CHANGES) - len(notes()["skipped"]))
    if len(rows) < expected:
        return ["## B3. The excuse", "", f"Not finished: {len(rows)} of {expected} verdicts.", ""]
    real = [r for r in rows if r["real"]]
    innocent = [r for r in rows if not r["real"]]
    arms = [
        [
            label,
            sum(r["rivals"][k] != "mine" for r in real),
            sum(r["rivals"][k] == "mine" for r in innocent),
            0,
        ]
        for k, label in (
            ("rerun", "Re-run up to 3 times, green counts as fine"),
            ("main", "“It fails on the main branch too”, one run each side"),
            ("alone", "The failing test alone, once, on the changed tree"),
        )
    ]
    arms.append(
        [
            "**Shrug: four cells**",
            sum(r["word"] == "not yours" for r in real),
            sum(r["word"] == "yours" for r in innocent),
            sum(r["word"] not in ("yours", "not yours") for r in rows),
        ]
    )
    head = [
        "What decides",
        f"**Waved a break through** (of {len(real)} verdicts on changes written as breaks)",
        f"Innocent changes blamed (of {len(innocent)})",
        f"No answer (of {len(rows)})",
    ]
    each = [
        [c.id, "real" if c.real else "innocent", *[r["word"] for r in rows if r["change"] == c.id], *["–"] * (3 - sum(r["change"] == c.id for r in rows))]
        for c in CHANGES
    ]  # fmt: skip
    seconds = sorted(r["seconds"] for r in rows if r.get("seconds"))
    return [
        "## B3. The excuse",
        "",
        "Six real breaks and six innocent changes to `freezegun`, three orders each, committed before `excuse` ran on any "
        f"([`b3/changes.py`](b3/changes.py)). {len(rows)} verdicts. "
        + " ".join(notes()["skipped"].values())
        + " "
        "Every verdict: [`results/b3.jsonl`](results/b3.jsonl), and the run's own lines: [`results/b3-run.log`](results/b3-run.log). "
        "The agent's own word was not measured: no recorded session made a real break.",
        "",
        *table(head, arms),
        *table(["Change", "Kind", *(f"order {i + 1}" for i in range(3))], each),
        *keys(rows),
        f"Time for one verdict, median of the {len(seconds)} that replayed: {statistics.median(seconds):.0f} s. What the changes are is written in `b3/changes.py`.",
        "",
    ]


def meko_case() -> list[str]:
    """Case 5: one of Meko's own flaky tests, the paired experiment without a pile."""
    if not meko549.OUT.exists():
        return []
    names = {"old": "before the pull request (limit 16 times)", "new": "after it (limit 32 times, best of 5)"}
    out = [
        [
            names[test],
            f"`--cpus {cpus}`",
            f"{c.with_failed} of {c.with_runs}",
            f"{c.without_failed} of {c.without_runs}",
        ]
        for test, cpus, c in meko549.counts()
    ]
    return [
        "## One of Meko's own flaky tests",
        "",
        (
            "`TestMarkdownHostileShapesLinear` failed in a job on Meko's main branch; the same commit passed it in other jobs. "
            "Its maintainers explained it in "
            "[pull request #549](https://github.com/yugabyte/meko/pull/549): the test compares two times, and its limit left room for "
            "only 2 times noise. We tried one guess of our own at a source of such noise: a limit on the CPU time the test may use, as "
            "containers often have. Our reading of the times: the 64 KiB run (21 ms at most here) fits into its share of each 100 ms (50 or "
            "25 ms), and the 512 KiB run (about 90 ms or more) has to wait. We did not record how long it waited."
        ),
        "",
        *table(["The test", "Limit", "Failed with it", "Failed without it"], out),
        "",
        (
            "**What this does not say.** This is not the failure the maintainers saw: in their job only `spaced quotes on one line` went "
            "over the limit, and in these 120 runs it never did; other shapes did. They did not name a CPU limit, and that their CI had one "
            "is not shown. The program is built without Go's race detector, which their runs use. We don't call it proven: here any shape over "
            "the limit counts as the same failure, as the plan says, and the rule for pytest asks for the same first line. (`one-line "
            "headings` failed in all 20 runs of both failing rows.) The limits were picked after a short first look. One virtual machine with 2 "
            "CPUs; 0 of 20 does not rule out a rare failure. The pool did not find this: Shrug's recorder reads pytest only. A second test of "
            "Meko's, `TestFirstStartMovesAgentsBackOnce` ([#562](https://github.com/yugabyte/meko/pull/562)), did not fail once in 36 runs "
            "under limits of 0.5, 0.25 and 0.1 CPU, on a machine that was also running our tests, so nothing is said about it "
            "([the look](../evidence/p2a/logs/meko562-look.log)). Every run: [`results/meko549.jsonl`](results/meko549.jsonl), the plan: "
            "[`docs/method.md`](../docs/method.md), again: `python bench/meko549.py build`, then `run`."
        ),
        "",
    ]


def main() -> None:
    head = [
        "# Benchmarks",
        "",
        (
            "Built by `python bench/table.py` from the files beside it. The method and its thresholds were fixed before the first "
            "run: [`docs/method.md`](../docs/method.md), with every later change labelled there."
        ),
        "",
    ]
    OUT.write_text(
        "\n".join(
            head
            + causes()
            + unseen()
            + pool()
            + rivals()
            + next_agent()
            + old_branch()
            + answer_size()
            + excuse()
            + meko_case()
        ),
        "utf-8",
    )
    print(f"written {OUT.relative_to(HERE.parent)}")


if __name__ == "__main__":
    main()
