/** A shared entry as Shrug writes it into Meko (src/shrug/memory.py, `paragraph`), read back line by line. */
export type Entry = { number: string; title: string; because: string; simulated: boolean; approvedOn: string; file: string };

const line = (text: string, start: string) => text.split("\n").find((l) => l.startsWith(start))?.slice(start.length).trim() ?? "";

export function entry(text: string): Entry | null {
  const number = /^\[shrug cause\/1\] case (\d+) /.exec(text)?.[1];
  const title = /^Known cause of failing tests in \S+: (.+)$/m.exec(text)?.[1];
  const file = title && /^(\S+) breaks tests that run after it\./.exec(title)?.[1];
  if (!number || !title || !file) return null;
  return {
    number,
    title,
    file,
    because: line(text, "Why, as written at the approval:") || line(text, "Why, in the maintainer's words:"),
    approvedOn: /^Approved by .* on (\d{4}-\d{2}-\d{2})/m.exec(text)?.[1] ?? "",
    simulated: /^Approved by .*, simulated/m.test(text),
  };
}

/** The same test as on a run card: did the guilty file run before the test that failed, and is that test part of the cause? */
export function fits(e: Entry, order: string[], failed: string): boolean {
  const at = order.indexOf(failed);
  return at > 0 && order.slice(0, at).some((t) => t.startsWith(`${e.file}::`)) && e.title.includes(failed);
}

/** What `shrug run` prints under the failure (src/shrug/know.py, `lines`): its first two lines. */
export function printed(e: Entry, failed: string): string {
  return (
    `shrug: KNOWN CAUSE, case ${e.number}${e.simulated ? " (approval simulated)" : ""}: ${e.title}${e.because ? ` ${e.because}` : ""}\n` +
    `Your run matches: ${e.file} ran first, and ${failed} failed after it.`
  );
}
