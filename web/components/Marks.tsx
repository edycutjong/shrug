type Props = { failed: number; runs: number; label: string; words?: string; open?: number; openWords?: string };

/** One mark for each run: filled when it failed, half filled when there is no answer, empty when it passed. */
export function Marks({ failed, runs, label, words = "failed", open = 0, openWords = "" }: Props) {
  return (
    <div className="marks">
      <span className="label">{label}</span>
      <span aria-hidden="true" className="row">
        {Array.from({ length: runs }, (_, i) => (
          <i key={i} className={i < failed ? "full" : i < failed + open ? "half" : "empty"} />
        ))}
      </span>
      <b>{failed} of {runs} {words}{open ? <span>, {open} {openWords}</span> : null}</b>
    </div>
  );
}
