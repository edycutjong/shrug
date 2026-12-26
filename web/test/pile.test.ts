import { expect, test } from "vitest";
import pile from "../data/pile.json";
import site from "../data/site.json";
import { chain, sums, type PileRun } from "../lib/pile";

const runs = pile.runs as PileRun[];

test("the three groups on the case page add up to the failed runs", () => {
  const s = sums(runs);
  expect([s.runs, s.failed, s.said.length, s.aside.length, s.silent]).toEqual([82, 53, 6, 4, 43]);
  expect(s.said.length + s.aside.length + s.silent).toBe(s.failed);
});

test("a run that did not fail is in no group, whatever its source says", () => {
  const run = (source: string | null, fails: string[]): PileRun => ({ run: "r", agent: "a", tool: "cursor", source, words: "", aside: "", fails });
  expect(sums([run("silent", []), run("silent", ["t"]), run(null, ["t"])])).toMatchObject({ failed: 2, silent: 2 });
});

test("the chain: 1 test and 14 more, the rest are not claimed", () => {
  const c = chain(runs, site.case.pattern as Record<string, string[]>, "tests/test_datetimes.py::test_min_and_max");
  expect(c).toEqual({
    followers: 14, failing: 37, others: 22, runs: 40, runsAfter: 38,
    always: ["tests/test_class_import.py::test_import_after_start"], unclear: 8, unlisted: 13,
  });
  expect(site.case.pattern).toHaveProperty(["tests/test_datetimes.py::test_min_and_max"]);
});
