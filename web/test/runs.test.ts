import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { parse, tally } from "../lib/runs";

test("failures are split by whether the file had already run", () => {
  const t = tally(
    [
      { order_seed: "1", results: [["u.py::x", "passed"], ["a.py::t", "failed"]] },
      { order_seed: "2", results: [["a.py::t", "passed"], ["u.py::x", "passed"]] },
      { order_seed: "3", results: [["u.py::x", "passed"], ["a.py::t", "skipped"]] },
    ],
    "u.py",
  );
  expect(t).toEqual({ runs: 3, failures: 1, tests: 1, after: 1, without: 0, chances: 1 });
});

test("the recorded freezegun runs: every failure came after test_utils.py", () => {
  const runs = parse(readFileSync(new URL("../../data/runs/freezegun-script.jsonl", import.meta.url), "utf8"));
  expect(tally(runs, "tests/test_utils.py")).toEqual({
    runs: 60,
    failures: 260,
    tests: 22,
    after: 260,
    without: 0,
    chances: 726,
  });
});
