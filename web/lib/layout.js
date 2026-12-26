// The map of freezegun's test folder: one street per test file, one door per failing test, one crossroads
// where the pump stands. Computed once on the server from data/pile.json.
import { layout } from "./map.js";

export const W = 960;
export const H = 800;
export const PUMP = { x: 480, y: 418 };
const C = [PUMP.x, PUMP.y];

// name, width, points from the crossroads outwards, where its name stands (fraction of the way)
const STREETS = {
  datetimes: { pts: [C, [330, 392], [150, 410], [-30, 372]], width: 34, label: "DATETIMES", at: 0.8, flip: 1 },
  ticking: { pts: [C, [468, 280], [500, 140], [488, -30]], width: 32, label: "TICKING", at: 0.72 },
  class_import: { pts: [C, [630, 434], [800, 398], [990, 420]], width: 32, label: "CLASS IMPORT", at: 0.76 },
  warnings: { pts: [C, [402, 552], [318, 672], [262, 830]], width: 28, label: "WARNINGS", at: 0.72, flip: 1 },
  errors: { pts: [C, [522, 570], [518, 690], [544, 830]], width: 28, label: "ERRORS", at: 0.76 },
  asyncio: { pts: [C, [592, 306], [722, 196], [838, -30]], width: 28, label: "ASYNCIO", at: 0.74 },
  uuid: { pts: [C, [352, 268], [222, 170], [96, -30]], width: 26, label: "UUID", at: 0.7, flip: 1 },
  import_alias: { pts: [C, [622, 546], [752, 668], [884, 830]], width: 22, label: "ALIAS", at: 0.82 },
  class_decorator: { pts: [[752, 668], [860, 636], [990, 660]], width: 16, label: "DECORATOR", at: 0.55 },
  repr: { pts: [[800, 398], [872, 318], [990, 288]], width: 16, label: "REPR", at: 0.6 },
  utils: { pts: [C, [350, 494], [222, 516]], width: 22, label: "UTILS", at: 0.42, flip: 1 },
};

export const street = (test) => test.split("::")[0].split("/").pop().replace(/^test_/, "").replace(/\.py$/, "");

/** Doors: the tests of one file take both sides of its street, the sides balanced by how often each failed. */
function doors(counts) {
  const by = {};
  for (const [test, n] of Object.entries(counts)) (by[street(test)] ||= []).push([test, n]);
  const found = {};
  for (const [file, tests] of Object.entries(by)) {
    tests.sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
    const sides = [[], []];
    const sum = [0, 0];
    for (const [test, n] of tests) {
      const i = sum[0] <= sum[1] ? 0 : 1;
      sides[i].push(test);
      sum[i] += n;
    }
    const [from, to] = file === "utils" ? [0.45, 0.6] : ["class_decorator", "repr"].includes(file) ? [0.35, 0.75] : [0.22, 0.68];
    sides.forEach((list, i) =>
      list.forEach((test, j) => {
        const t = from + ((j + 0.5) / list.length) * (to - from);
        found[test] = [file, +t.toFixed(3), i ? -1 : 1];
      }),
    );
  }
  return found;
}

export function caseMap(data) {
  const counts = {};
  for (const run of data.runs) for (const test of run.fails) counts[test] = (counts[test] ?? 0) + 1;
  const houses = {};
  for (const [file, n] of Object.entries(data.houses)) houses[street(file)] = n;
  const streets = Object.fromEntries(
    Object.entries(STREETS).map(([id, s]) => [
      id,
      { pts: s.pts, width: s.width, names: [{ t: s.label, at: s.at, size: s.width < 24 ? 12 : 14, flip: s.flip }] },
    ]),
  );
  const drawn = layout({
    w: W,
    h: H,
    cell: [19, 23],
    fig: 0.68,
    clear: 15,
    doorGap: 22,
    near: [24, 30],
    margin: 0.5,
    plaza: 50,
    seed: 4,
    id: "m",
    streets,
    doors: doors(counts),
    houses,
    counts,
    pump: { x: PUMP.x, y: PUMP.y - 4, s: 0 },
    keepout: [],
  });
  // the pile of each test in the order of the runs
  const seen = {};
  const at = {};
  for (const f of drawn.figures) at[`${f.t}#${f.k}`] = f;
  const figures = [];
  data.runs.forEach((run, i) => {
    for (const test of run.fails) {
      const k = (seen[test] = (seen[test] ?? -1) + 1);
      const f = at[`${test}#${k}`];
      if (f) figures.push({ x: f.x, y: f.y, t: test, r: i });
    }
  });
  figures.sort((a, b) => a.y - b.y);
  const total = Object.values(counts).reduce((a, b) => a + b, 0);
  const targets = {};
  for (const [file, s] of Object.entries(STREETS)) targets[`tests/test_${file}.py`] = point(s.pts, 0.45);
  return { underlay: drawn.underlay, figures, doors: drawn.doors, targets, missing: total - figures.length };
}

// where a guess that names a file points: the middle of that file's street
function point(pts, t) {
  const i = Math.min(pts.length - 2, Math.floor(t * (pts.length - 1)));
  const u = t * (pts.length - 1) - i;
  return [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u].map(Math.round);
}
