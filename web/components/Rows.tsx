import type { ReactNode } from "react";

/** A table that becomes a stack of cards on a phone: every cell knows its column's name. The first cell names the row. */
export function Rows({ head, rows }: { head: string[]; rows: { key: string; ours?: boolean; cells: ReactNode[] }[] }) {
  return (
    <div className="scroll stacked">
      <table>
        <thead>
          <tr>{head.map((h) => <th key={h} scope="col">{h}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map(({ key, ours, cells }) => (
            <tr key={key} className={ours ? "ours" : undefined}>
              <th scope="row">{cells[0]}</th>
              {cells.slice(1).map((c, i) => <td key={head[i + 1]} data-label={head[i + 1]}>{c}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
