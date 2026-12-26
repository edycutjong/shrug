// The map of freezegun's test folder: one street per test file, one door per failing test, one crossroads
// where the pump stands. Computed once on the server from data/pile.json.
import { layout } from "./map.js";

export const W = 1600;
export const H = 1000;
export const PUMP = { x: 1120, y: 480 };
const C = [PUMP.x, PUMP.y];
/** How large one figure is drawn. */
export const FIG = 0.9;
/** The unbuilt ground on the left, where the sheet carries its title and the case slips. No figure stands here. */
const TITLE = [0, 0, 590, 1000];

// name, width, points from the crossroads outwards, where its name stands (fraction of the way)
const STREETS = {
  datetimes: { pts: [C, [930, 440], [762, 484], [664, 690], [610, 1040]], width: 44, label: "DATETIMES", at: 0.74, flip: 1 },
  ticking: { pts: [C, [1106, 320], [1146, 150], [1128, -40]], width: 40, label: "TICKING", at: 0.74 },
  class_import: { pts: [C, [1290, 500], [1470, 452], [1650, 480]], width: 40, label: "CLASS IMPORT", at: 0.78 },
  warnings: { pts: [C, [1036, 640], [942, 800], [890, 1040]], width: 36, label: "WARNINGS", at: 0.72, flip: 1 },
  errors: { pts: [C, [1168, 660], [1160, 820], [1192, 1040]], width: 36, label: "ERRORS", at: 0.76 },
  asyncio: { pts: [C, [1246, 340], [1400, 210], [1540, -40]], width: 36, label: "ASYNCIO", at: 0.74 },
  uuid: { pts: [C, [986, 300], [846, 176], [742, -40]], width: 34, label: "UUID", at: 0.7, flip: 1 },
  import_alias: { pts: [C, [1282, 628], [1424, 770], [1576, 1040]], width: 28, label: "ALIAS", at: 0.82 },
  class_decorator: { pts: [[1424, 770], [1540, 732], [1650, 756]], width: 22, label: "DECORATOR", at: 0.56 },
  repr: { pts: [[1470, 452], [1536, 336], [1650, 290]], width: 22, label: "REPR", at: 0.6 },
  utils: { pts: [C, [966, 566], [826, 598]], width: 28, label: "UTILS", at: 0.46, flip: 1 },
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
      { pts: s.pts, width: s.width, names: [{ t: s.label, at: s.at, size: s.width < 30 ? 14 : 17, flip: s.flip }] },
    ]),
  );
  const drawn = layout({
    w: W,
    h: H,
    cell: [25, 30],
    fig: FIG,
    clear: 15,
    doorGap: 22,
    near: [24, 30],
    margin: 0.5,
    plaza: 62,
    house: 1.25,
    seed: 4,
    id: "m",
    streets,
    doors: doors(counts),
    houses,
    counts,
    pump: { x: PUMP.x, y: PUMP.y - 4, s: 0 },
    keepout: [TITLE],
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
