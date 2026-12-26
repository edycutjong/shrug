import { describe, expect, it } from "vitest";

import { entry, fits, printed } from "../lib/entry";

const TEXT = [
  "[shrug cause/1] case 1 · key 65f0 · proof c2a3",
  "Known cause of failing tests in freezegun: tests/test_utils.py breaks tests that run after it. It breaks tests/test_datetimes.py::test_min_and_max, and more.",
  "Why, as written at the approval: reload(api) makes new classes.",
  "Approved by the build script on 2026-12-27, simulated: a script said yes, no person did.",
].join("\n");
const MIN = "tests/test_datetimes.py::test_min_and_max";
const SKIP = "tests/test_utils.py::test_should_skip_non_cpython";

describe("a shared entry", () => {
  const e = entry(TEXT)!;
  it("is read back", () => {
    expect(e).toEqual({
      number: "1", file: "tests/test_utils.py", because: "reload(api) makes new classes.", simulated: true, approvedOn: "2026-12-27",
      title: "tests/test_utils.py breaks tests that run after it. It breaks tests/test_datetimes.py::test_min_and_max, and more.",
    });
    expect(entry(TEXT.replace("Why, as written at the approval:", "Why, in the maintainer's words:"))).toEqual(e);
    expect(entry("anything else")).toBeNull();
  });
  it("fits only a run in which the guilty file came first", () => {
    expect(fits(e, [SKIP, MIN], MIN)).toBe(true);
    expect(fits(e, [MIN], MIN)).toBe(false);
    expect(fits(e, [MIN, SKIP], MIN)).toBe(false);
    expect(fits(e, [SKIP, "tests/test_x.py::other"], "tests/test_x.py::other")).toBe(false);
  });
  it("is printed as the command line prints it, and says when nobody but a script approved", () => {
    expect(printed(e, MIN)).toContain("KNOWN CAUSE, case 1 (approval simulated): tests/test_utils.py breaks");
    expect(printed({ ...e, simulated: false }, MIN)).toContain("KNOWN CAUSE, case 1: tests/test_utils.py breaks");
  });
});
