import { expect, test } from "vitest";
import pile from "../data/pile.json";
import { told, years } from "../components/RunIt";
import { aimFor, alone, NAMED, RUNS, status } from "../lib/view";

test("without the pool, 2 of the 9 agents that saw failures had enough runs of their own", () => {
  expect(alone(RUNS)).toEqual({ agents: 12, failed: 9, named: 2 });
  expect(status({ mode: "alone", n: RUNS })).toContain("9 of 12 saw tests fail; 2 of them could name the file");
});

test("the pile names nothing before run 12", () => {
  expect(NAMED).toBe(12);
  expect(status({ mode: "cause", n: 11 })).toContain("Not enough yet");
  expect(status({ mode: "cause", n: RUNS })).toContain("82 runs, 464 failed tests. 417 came after tests/test_utils.py.");
});

test("a failure that did not come after the file never points at it", () => {
  let shrugs = 0;
  pile.runs.forEach((run, r) => {
    for (const t of run.fails) {
      const aim = aimFor(t, r, { mode: "cause", n: RUNS });
      expect(aim === null).toBe((run.other as string[]).includes(t));
      shrugs += Number(aim === null);
      expect(aimFor(t, r, { mode: "apart", n: RUNS })).toBeNull();
    }
  });
  expect(shrugs).toBe(464 - 417);
});

test("pytest's report is cut to the lines that answer the question", () => {
  const text = [
    "============================= test session starts ==============================",
    "tests/test_utils.py::test_a PASSED                                       [ 50%]",
    "tests/test_datetimes.py::test_b FAILED                                   [100%]",
    "FAILED tests/test_datetimes.py::test_b - AssertionError",
    "=========== 1 failed, 1 passed in 1326499197.79s (15352 days, 23:59:57) ===========",
  ].join("\n");
  expect(told(text)).toEqual(["test_utils.py::test_a PASSED", "test_datetimes.py::test_b FAILED", "1 failed, 1 passed in 1326499197.79s (15352 days, 23:59:57)"]);
  expect(years(text)).toBe(42);
  expect(years("1 passed in 0.43s")).toBeNull();
});
