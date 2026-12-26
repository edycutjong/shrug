import { figure, rnd } from "../lib/map.js";

/** One figure from the map, drawn large: it shrugs, or it points to its right. */
export function Person({ knows, paper = "var(--card)", color }: { knows: boolean; paper?: string; color?: string }) {
  const svg = figure(20, 19, 1, knows ? [400, 30] : null, { r: rnd(5), filled: false, halo: paper }) as string;
  return (
    <svg
      className="person"
      viewBox="0 0 44 36"
      aria-hidden="true"
      style={color ? ({ "--ink": color, "--before": color } as React.CSSProperties) : undefined}
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  );
}
