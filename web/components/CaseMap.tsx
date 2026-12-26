"use client";

import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";

import pile from "../data/pile.json";
import map from "../data/map.json";
import { figure, plate, pump, rnd } from "../lib/map.js";

type Sort = "cause" | "name";
type Box = { x: number; y: number; w: number; h: number };

const RUNS = pile.runs.length;
/** The first run at which the pile names a suspect. */
const NAMED = pile.sizes.findIndex((s) => s.suspects.length > 0) + 1;
const SCALE = 0.68;
const SHORT = (test: string) => test.replace(/^tests\//, "");
const FULL: Box = { x: 0, y: 0, w: map.w, h: map.h };
const CROP: Box = { x: map.pump.x - 190, y: map.pump.y - 225, w: 380, h: 420 };
const doors = map.doors as Record<string, { x: number; y: number }>;
const targets = map.targets as unknown as Record<string, [number, number]>;
const PUMP_AIM: [number, number] = [map.pump.x, map.pump.y - 46];
const SMALL = "(max-width: 699px)";
const never = () => () => {};
const onResize = (changed: () => void) => {
  const query = window.matchMedia(SMALL);
  query.addEventListener("change", changed);
  return () => query.removeEventListener("change", changed);
};

/** Where a figure of this test points, or null for a shrug. A failure that did not come after the named file never points at it. */
function aimFor(test: string, r: number, n: number, sort: Sort): [number, number] | null {
  const size = pile.sizes[n - 1]!;
  if (sort === "cause") return size.suspects.length && !(pile.runs[r]!.other as string[]).includes(test) ? PUMP_AIM : null;
  const guess = (size.byName as Record<string, string | undefined>)[test];
  if (!guess) return null;
  const door = doors[guess];
  if (door) return [door.x, door.y];
  return guess === "tests/test_utils.py" ? PUMP_AIM : (targets[guess] ?? null);
}

export function status(n: number): string {
  const s = pile.sizes[n - 1]!;
  const head = `${n} ${n === 1 ? "run" : "runs"}, ${s.failures} failures in ${s.names} tests.`;
  if (!s.suspects.length) return `${head} Not enough yet.`;
  if (n === RUNS) return `${head} ${s.after} came after tests/test_utils.py. Proven on one test: 20 of 20 fail with it, 0 of 20 without.`;
  return `${head} Suspect: ${s.suspects.join(", ")}. Not proven.`;
}

function byNameStatus(n: number): string {
  const s = pile.sizes[n - 1]!;
  const guesses = Object.values(s.byName as Record<string, string>);
  const places = new Set(guesses).size;
  return `Sorted by test name, ${n} runs: ${guesses.length} of ${s.tests} failing tests point somewhere (${places} ${places === 1 ? "place" : "places"}), ${s.tests - guesses.length} shrug.`;
}

function when(started: string): string {
  return `${started.slice(8, 10)} Dec, ${started.slice(11, 16)} UTC`;
}

export function CaseMap() {
  const [n, setN] = useState(RUNS);
  const [sort, setSort] = useState<Sort>("cause");
  const [picked, setPicked] = useState<number | null>(null);
  const ready = useSyncExternalStore(never, () => true, () => false);
  const narrow = useSyncExternalStore(onResize, () => window.matchMedia(SMALL).matches, () => false);
  const [turns, setTurns] = useState(false);
  const playing = useRef<ReturnType<typeof setTimeout> | null>(null);

  const stop = useCallback(() => {
    if (playing.current) clearTimeout(playing.current);
    playing.current = null;
  }, []);

  // The runs drop in once, in the order in which they were made. The replay slows down where it matters:
  // the shrugs gather one run at a time, the hands turn at the run that names a suspect, then the rest pour in.
  const play = useCallback(() => {
    stop();
    setTurns(true);
    setPicked(null);
    const step = (at: number) => {
      setN(at);
      if (at >= RUNS) return stop();
      const [wait, next] = at < NAMED - 1 ? [110, at + 1] : at === NAMED - 1 ? [350, NAMED] : at === NAMED ? [1300, at + 2] : [40, at + 2];
      playing.current = setTimeout(() => step(Math.min(next, RUNS)), wait);
    };
    step(1);
  }, [stop]);

  useEffect(() => {
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const soon = still ? null : setTimeout(play, 0);
    return () => {
      if (soon) clearTimeout(soon);
      stop();
    };
  }, [play, stop]);

  const box = narrow ? CROP : FULL;
  const inside = useCallback(
    (x: number, y: number) => x > box.x + 12 && x < box.x + box.w - 12 && y > box.y + 18 && y < box.y + box.h - 12,
    [box],
  );
  const cut = map.figures.filter((f) => f.r < n && !inside(f.x, f.y)).length;

  const figures = useMemo(
    () => map.figures.map((f, i) => {
      if (f.r >= n || !inside(f.x, f.y)) return null;
      const run = pile.runs[f.r]!;
      const aim = aimFor(f.t, f.r, n, sort);
      const said = run.source === "said" && !run.aside;
      const turn = turns && aim !== null;
      let svg = figure(f.x, f.y, SCALE, aim, { r: rnd(i + 11), filled: said, turn }) as string;
      // an open head with a dash: the agent said nothing
      if (run.source !== "said") svg += `<path d="M${f.x - 2},${f.y - 10.4 * SCALE}h4" stroke="var(--ink)" stroke-width="1.1"/>`;
      const delay = aim ? Math.min(600, Math.hypot(f.x - map.pump.x, f.y - map.pump.y) * 1.4) : 0;
      return (
        <g key={i} className={turns ? "fig arrive" : "fig"} data-i={i}>
          <g
            key={`${aim ? 1 : 0}-${sort}`}
            className={turn ? "turn" : undefined}
            style={turn ? ({ "--d": `${Math.round(delay)}ms` } as React.CSSProperties) : undefined}
            dangerouslySetInnerHTML={{ __html: svg }}
          />
        </g>
      );
    }),
    [n, sort, turns, inside],
  );

  const size = pile.sizes[n - 1]!;
  const suspect = size.suspects.length > 0;
  const proven = suspect && n === RUNS;
  const chosen = picked === null ? null : (map.figures[picked] ?? null);
  const run = chosen ? (pile.runs[chosen.r] ?? null) : null;

  const pick = (e: React.MouseEvent | React.PointerEvent) => {
    const g = (e.target as Element).closest("[data-i]");
    if (g) setPicked(Number(g.getAttribute("data-i")));
  };

  return (
    <div className={ready ? "casemap ready" : "casemap"}>
      <div className="sheet">
        <svg
          viewBox={`${box.x} ${box.y} ${box.w} ${box.h}`}
          role="img"
          aria-label={`Map of one test folder. Each street is a test file, each figure one test failure in one agent's run. ${status(n)}`}
          onClick={pick}
          onPointerOver={(e) => e.pointerType === "mouse" && pick(e)}
        >
          <g dangerouslySetInnerHTML={{ __html: map.underlay }} />
          <g className="figures">{figures}</g>
          {sort === "cause" && suspect && !proven ? (
            <g>
              <circle cx={map.pump.x} cy={map.pump.y - 34} r="40" fill="var(--bg)" stroke="var(--ink)" strokeWidth="3" strokeDasharray="8 7" />
              <text x={map.pump.x} y={map.pump.y - 28} textAnchor="middle" className="plate-q">?</text>
            </g>
          ) : null}
          {sort === "cause" && proven ? (
            <g>
              <circle className="ring" cx={map.pump.x} cy={map.pump.y - 34} r="40" />
              <g className="pumped" dangerouslySetInnerHTML={{
                __html: pump(map.pump.x, map.pump.y + 4, 0.98) + plate(map.pump.x, map.pump.y + 10, "tests/test_utils.py", 17),
              }} />
            </g>
          ) : null}
        </svg>
        {run && chosen ? (
          <div className="shrugcard" role="status">
            <button type="button" className="close" onClick={() => setPicked(null)} aria-label="Close">×</button>
            <p className="quote">{run.source === "said" ? `“${run.words}”` : "Said nothing. The run failed and the agent went on."}</p>
            {run.aside ? <p className="meta">Not counted as a shrug: {run.aside}.</p> : null}
            <p className="meta">
              {run.tool === "cursor" ? "Cursor" : "Claude Code"} · agent {run.agent} · {when(run.started)}
              <br />
              <code>{SHORT(chosen.t)}</code>
            </p>
          </div>
        ) : null}
      </div>

      <div className="controls">
        <label className="slider">
          <span>Runs in the pile, all by coding agents: <b>{n}</b> of {RUNS}</span>
          <input type="range" min={1} max={RUNS} value={n} onChange={(e) => { stop(); setTurns(true); setN(Number(e.target.value)); }} />
        </label>
        <fieldset className="switch">
          <legend className="vh">How the failures are sorted</legend>
          {(["cause", "name"] as Sort[]).map((value) => (
            <label key={value} className={sort === value ? "on" : ""}>
              <input type="radio" name="sort" checked={sort === value} onChange={() => { stop(); setTurns(true); setSort(value); }} />
              {value === "cause" ? "Sort by cause" : "Sort by test name"}
            </label>
          ))}
        </fieldset>
        <button type="button" className="quiet" onClick={play}>Replay</button>
      </div>
      <p className="status" aria-live="polite">{sort === "cause" ? status(n) : byNameStatus(n)}</p>
      {narrow && cut ? <p className="cut">The crop shows the crossroads; {cut} more figures stand further out.</p> : null}
      <ul className="legend">
        <li><i className="head said" /> an agent that waved it away (tap to read it)</li>
        <li><i className="head silent" /> said nothing</li>
        <li><i className="head other" /> said something else</li>
        <li><i className="door" /> one test</li>
        <li><i className="red" /> the file that ran before the failures that point</li>
      </ul>
      <details className="astable">
        <summary>Read as a table</summary>
        <Table n={n} />
      </details>
    </div>
  );
}

function Table({ n }: { n: number }) {
  const counts = new Map<string, number>();
  for (const run of pile.runs.slice(0, n)) for (const t of run.fails) counts.set(t, (counts.get(t) ?? 0) + 1);
  const byName = pile.sizes[n - 1]!.byName as Record<string, string | undefined>;
  return (
    <table>
      <thead>
        <tr><th>Test</th><th>Failed</th><th>Sorted by test name, it points to</th></tr>
      </thead>
      <tbody>
        {[...counts].sort((a, b) => b[1] - a[1]).map(([test, failed]) => (
          <tr key={test}>
            <td><code>{SHORT(test)}</code></td>
            <td>{failed}</td>
            <td>{byName[test] ? <code>{SHORT(byName[test])}</code> : "no file found"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
