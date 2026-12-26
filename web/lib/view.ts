import map from "../data/map.json";
import pile from "../data/pile.json";

/** How the failures are looked at: as the agents left them, each agent on its own, test by test, or all together. */
export type Mode = "apart" | "alone" | "name" | "cause";
export type View = { mode: Mode; n: number; pump: "none" | "suspect" | "proven"; focus: number | null; next: boolean };
export type Point = [x: number, y: number];

export const RUNS = pile.runs.length;
export const FILE = "tests/test_utils.py";
/** The first run at which the pile names a suspect. */
export const NAMED = pile.sizes.findIndex((s) => s.suspects.length > 0) + 1;
/** All runs together. */
export const ALL = { failures: pile.sizes.at(-1)!.failures, after: pile.sizes.at(-1)!.after };
export const PUMP_AIM: Point = [map.pump.x, map.pump.y - 56];

const doors = map.doors as Record<string, { x: number; y: number }>;
const targets = map.targets as unknown as Record<string, Point>;

/** The last run of each agent among the first n. */
const LAST = pile.runs.map((_, i) => new Map(pile.runs.slice(0, i + 1).map((r) => [r.agent, r])));
export const lastRuns = (n: number) => LAST[n - 1]!;

/** The agents one by one after n runs, those that could name the file first. */
export function agents(n: number) {
  const runs = pile.runs.slice(0, n);
  return [...lastRuns(n).values()]
    .map((r) => {
      const theirs = runs.filter((x) => x.agent === r.agent);
      return { agent: r.agent, runs: theirs.length, failed: theirs.some((x) => x.fails.length > 0), named: r.own.length > 0 };
    })
    .sort((a, b) => Number(b.named) - Number(a.named) || Number(b.failed) - Number(a.failed) || b.runs - a.runs);
}

/** What each agent could name from its own runs only, after n runs of all. */
export function alone(n: number) {
  const last = [...lastRuns(n).values()];
  const failed = new Set(pile.runs.slice(0, n).filter((r) => r.fails.length).map((r) => r.agent));
  return { agents: last.length, failed: failed.size, named: last.filter((r) => r.own.length > 0).length };
}

/** Where a figure points, or null for a shrug. A failure that did not come after the named file never points at it. */
export function aimFor(test: string, r: number, view: Pick<View, "mode" | "n">): Point | null {
  if (view.mode === "apart") return null;
  const size = pile.sizes[view.n - 1]!;
  const run = pile.runs[r]!;
  const other = (run.other as string[]).includes(test);
  if (view.mode === "cause") return size.suspects.length && !other ? PUMP_AIM : null;
  if (view.mode === "alone") return !other && lastRuns(view.n).get(run.agent)!.own.length ? PUMP_AIM : null;
  const guess = (size.byName as Record<string, string | undefined>)[test];
  if (!guess) return null;
  const door = doors[guess];
  if (door) return [door.x, door.y];
  return guess === FILE ? PUMP_AIM : (targets[guess] ?? null);
}

export function status(view: Pick<View, "mode" | "n">): string {
  const { mode, n } = view;
  const s = pile.sizes[n - 1]!;
  const head = `${n} ${n === 1 ? "run" : "runs"}, ${s.failures} failed ${s.failures === 1 ? "test" : "tests"}.`;
  if (mode === "alone") {
    const a = alone(n);
    return `Without Meko each agent has only its own runs. ${a.failed} of ${a.agents} saw tests fail; ${a.named} of them could name the file.`;
  }
  if (mode === "name") {
    const guesses = Object.values(s.byName as Record<string, string>);
    const places = new Set(guesses).size;
    return `${head} ${guesses.length} of ${s.tests} failing tests point somewhere (${places} ${places === 1 ? "place" : "places"}), ${s.tests - guesses.length} shrug.`;
  }
  if (!s.suspects.length) return `${head} Not enough yet.`;
  return `${head} ${s.after} came after ${FILE}. That makes it a suspect, not yet a proven cause.`;
}
