export type Run = { order_seed: string; results: [test: string, outcome: string][] };

export type Tally = { runs: number; failures: number; tests: number; after: number; without: number; chances: number };

/** Counts failures of other tests, split by whether `file` had already run in the same run. */
export function tally(runs: Run[], file: string): Tally {
  const broke = (o: string) => o === "failed" || o === "error";
  const victims = new Set(runs.flatMap((r) => r.results.filter(([, o]) => broke(o)).map(([t]) => t)));
  let after = 0;
  let without = 0;
  let chances = 0;
  for (const run of runs) {
    let seen = false;
    for (const [test, outcome] of run.results) {
      if (test.startsWith(file + "::")) seen = true;
      else if (victims.has(test) && outcome !== "skipped") {
        if (seen) after += Number(broke(outcome));
        else {
          chances += 1;
          without += Number(broke(outcome));
        }
      }
    }
  }
  return { runs: runs.length, failures: after + without, tests: victims.size, after, without, chances };
}

export function parse(text: string): Run[] {
  return text
    .split("\n")
    .filter(Boolean)
    .map((line) => JSON.parse(line) as Run);
}
