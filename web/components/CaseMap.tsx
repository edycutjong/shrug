"use client";

import { memo, useMemo, useRef, useState } from "react";

import map from "../data/map.json";
import pile from "../data/pile.json";
import { figure, pump, rnd, sign } from "../lib/map.js";
import { aimFor, ALL, alone, FILE, PUMP_AIM, type Point, type View } from "../lib/view";

/** On the street of the test that failed, near enough to the pump for a phone. */
const YOURS = { x: 950, y: 415 };
const NEXT = { x: 1316, y: 436 };
const SHORT = (test: string) => test.replace(/^tests\//, "");
const when = (started: string) => `${started.slice(8, 10)} Dec, ${started.slice(11, 16)} UTC`;

/** The part of the map that a phone shows below the button. Only these figures turn there on opening: animating all of them holds a slow phone up for a second. */
const onPhone = (f: { x: number; y: number }) => f.x > 640 && f.x < 1600 && f.y > 185 && f.y < 420;

type FigureProps = { i: number; aim: Point | null; shown: boolean; hot: boolean };

/** One failure. It is drawn pointing, from parts that CSS swings back into a shrug, so a turn moves it and never redraws it. */
const Figure = memo(
  function Figure({ i, aim, shown, hot }: FigureProps) {
    const f = map.figures[i]!;
    const run = pile.runs[f.r]!;
    const never = aim === null && (run.other as string[]).includes(f.t);
    const target = aim ?? PUMP_AIM;
    const [x, y] = target;
    const html = useMemo(() => {
      const svg = figure(f.x, f.y, map.fig, never ? null : [x, y], { r: rnd(i + 11), filled: run.source === "said" && !run.aside, turn: true }) as string;
      return { __html: svg };
    }, [f, i, never, run, x, y]);
    const far = Math.min(700, Math.hypot(f.x - map.pump.x, f.y - map.pump.y) * 1.15);
    return (
      <g className={`fig${hot ? " hot" : ""}${shown ? "" : " later"}`} data-i={i}>
        <g
          key={`${x},${y}`}
          className={`turn${aim ? " points" : ""}${onPhone(f) ? "" : " unseen"}${target === PUMP_AIM ? "" : " fresh"}`}
          style={{ "--d": `${Math.round(far)}ms` } as React.CSSProperties}
          dangerouslySetInnerHTML={html}
        />
      </g>
    );
  },
  (a, b) => String(a.aim) === String(b.aim) && a.hot === b.hot && a.shown === b.shown,
);

/** A larger figure on the map: the visitor's own run, or the next agent. */
function Guest({ at, label, side }: { at: { x: number; y: number }; label: string; side: 1 | -1 }) {
  const x = at.x + side * 6;
  const y = at.y - 34;
  const w = label.length * 10.6 + 26;
  return (
    <g className={side > 0 ? "guest right" : "guest"}>
      <circle cx={x} cy={y - 2} r="42" fill="var(--card)" stroke="var(--ink)" strokeWidth="3" />
      <g dangerouslySetInnerHTML={{ __html: figure(x, y, 1.75, PUMP_AIM, { r: rnd(3), filled: false, halo: "var(--card)" }) as string }} />
      <g transform={`translate(${side > 0 ? x + 44 - w : x - 44},${y - 80})`}>
        <rect width={w} height="32" rx="3" fill="var(--ink)" />
        <text x={w / 2} y="22" textAnchor="middle" className="guest-t">{label}</text>
      </g>
    </g>
  );
}

/** What the map says while nothing is proven: ink, never red. */
function Said({ text }: { text: string }) {
  const w = text.length * 9.4 + 26;
  return (
    <g transform={`translate(${map.pump.x - w / 2},${map.pump.y + 54})`}>
      <rect width={w} height="32" rx="3" fill="var(--ink)" />
      <text x={w / 2} y="22" textAnchor="middle" className="guest-t">{text}</text>
    </g>
  );
}

const Sample = ({ aim }: { aim: Point | null }) => (
  <svg viewBox="0 0 36 32" aria-hidden="true" dangerouslySetInnerHTML={{ __html: figure(18, 17, 0.95, aim, { r: rnd(5), filled: false, halo: "var(--bg)" }) as string }} />
);

type Card = { i: number; left: number; top: number };

export function CaseMap({ view, you, proof, label }: { view: View; you: string | null; proof: string; label: string }) {
  const stage = useRef<HTMLDivElement>(null);
  const [card, setCard] = useState<Card | null>(null);

  const figures = useMemo(
    () =>
      map.figures.map((f, i) => {
        const shown = f.r < view.n;
        return <Figure key={i} i={i} aim={shown ? aimFor(f.t, f.r, view) : null} shown={shown} hot={view.focus === f.r} />;
      }),
    [view],
  );

  const show = (e: React.MouseEvent | React.PointerEvent) => {
    const g = (e.target as Element).closest("[data-i]");
    if (!g || !stage.current) return e.type === "click" ? setCard(null) : undefined;
    const box = stage.current.getBoundingClientRect();
    const at = g.getBoundingClientRect();
    const width = Math.min(340, box.width - 24);
    const left = Math.max(12, Math.min(box.width - width - 12, at.left - box.left + at.width / 2 - width / 2));
    const below = at.bottom - box.top + 10;
    setCard({ i: Number(g.getAttribute("data-i")), left, top: below + 170 > box.height ? Math.max(8, at.top - box.top - 178) : below });
  };

  const chosen = card ? map.figures[card.i]! : null;
  const run = chosen ? pile.runs[chosen.r]! : null;
  const classes = ["figures", view.focus === null ? "" : "focused", view.next ? "resting" : ""].join(" ").trim();

  return (
    <div className="stage" id="map" ref={stage} onPointerLeave={() => setCard(null)}>
      <svg
        viewBox={`0 0 ${map.w} ${map.h}`}
        preserveAspectRatio="xMidYMid slice"
        role="img"
        aria-label={label}
        onClick={show}
        onPointerOver={(e) => e.pointerType === "mouse" && show(e)}
      >
        <g dangerouslySetInnerHTML={{ __html: map.underlay }} />
        <g className={classes}>{figures}</g>
        {view.pump === "suspect" ? (
          <g className="asked">
            <circle cx={map.pump.x} cy={map.pump.y - 6} r="50" fill="var(--bg)" stroke="var(--ink)" strokeWidth="3.5" strokeDasharray="10 8" />
            <text x={map.pump.x} y={map.pump.y + 8} textAnchor="middle" className="plate-q">?</text>
            <Said text={view.mode === "alone" ? `${alone(view.n).named} of ${alone(view.n).agents} agents could name it` : `suspect: ${pile.sizes[view.n - 1]!.after} failures came after one file`} />
          </g>
        ) : null}
        {view.pump === "proven" ? (
          <g>
            <circle className="ring" cx={map.pump.x} cy={map.pump.y - 44} r="52" />
            <g
              className="pumped"
              dangerouslySetInnerHTML={{ __html: pump(map.pump.x, map.pump.y + 6, 1.12) + sign(map.pump.x, map.pump.y + 14, `${ALL.after} of ${ALL.failures} failures came after`, FILE, proof) }}
            />
          </g>
        ) : null}
        {you ? <Guest at={YOURS} label={you} side={-1} /> : null}
        {view.next ? <Guest at={NEXT} label="the next agent" side={1} /> : null}
      </svg>
      <ul className="legend">
        <li className="unit">One figure: one failed test in one agent&rsquo;s run</li>
        <li><Sample aim={null} /> shrugs: no cause<span className="wide"> named</span> yet</li>
        <li><Sample aim={[400, 40]} /> points: failed after <span className="wide">the pump’s</span><span className="narrow">that</span> file</li>
        <li><svg viewBox="-46 -118 92 124" aria-hidden="true" dangerouslySetInnerHTML={{ __html: pump(0, 0, 1) }} /> the pump: the file they came after</li>
        <li className="wide"><i className="head said" /> waved away</li>
        <li className="wide"><i className="door" /> a failed test</li>
      </ul>
      {run && chosen && card ? (
        <div className="shrugcard" style={{ left: card.left, top: card.top }} role="status">
          <p className="quote">{run.source === "said" ? `“${run.words}”` : "No sentence like “flaky” or “unrelated” is on record for this run."}</p>
          <p className="meta">
            {run.aside ? `Not counted as a shrug: ${run.aside}. ` : ""}
            {run.tool === "cursor" ? "Cursor" : "Claude Code"}, agent {run.agent}, {when(run.started)}. <code>{SHORT(chosen.t)}</code>
          </p>
        </div>
      ) : null}
    </div>
  );
}

export function PileTable({ n }: { n: number }) {
  const counts = new Map<string, number>();
  for (const run of pile.runs.slice(0, n)) for (const t of run.fails) counts.set(t, (counts.get(t) ?? 0) + 1);
  const byName = pile.sizes[n - 1]!.byName as Record<string, string | undefined>;
  return (
    <table>
      <thead>
        <tr><th>Test</th><th>Failed</th><th>On its own, it points to</th></tr>
      </thead>
      <tbody>
        {[...counts].sort((a, b) => b[1] - a[1]).map(([test, failed]) => (
          <tr key={test}>
            <td><code>{SHORT(test)}</code></td>
            <td>{failed}</td>
            <td>{byName[test] ? <code>{SHORT(byName[test])}</code> : "nothing"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

