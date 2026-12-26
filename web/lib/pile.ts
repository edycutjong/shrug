export type PileRun = { run: string; agent: string; tool: string; source: string | null; words: string; aside: string; fails: string[]; other?: string[] };

/** Every failed run stands in exactly one of three groups: waved away in words, other words, no words. */
export function sums(runs: PileRun[]) {
  const failed = runs.filter((r) => r.fails.length > 0);
  const said = failed.filter((r) => r.source === "said" && !r.aside);
  const aside = failed.filter((r) => r.source === "said" && r.aside);
  return {
    runs: runs.length,
    failed: failed.length,
    said,
    aside,
    silent: failed.length - said.length - aside.length,
    sessions: new Set(runs.map((r) => r.agent)).size,
    failedSessions: new Set(failed.map((r) => r.agent)).size,
  };
}

/** Two parameters of one test are one test, as in the shared entry. */
export const bare = (test: string) => test.replace(/\[.*$/, "");

export function chain(runs: PileRun[], pattern: Record<string, string[]>, first: string) {
  const followers = new Set(Object.keys(pattern).filter((t) => pattern[t]!.length === 1 && pattern[t]![0] === first).map(bare));
  const failing = new Set(runs.flatMap((r) => r.fails).map(bare));
  const covered = new Set([first, ...followers]);
  const listed = new Set(Object.keys(pattern).map(bare).filter((t) => !covered.has(t)));
  const always = Object.keys(pattern).filter((t) => t !== first && pattern[t]!.join() === "always").map(bare);
  return {
    always,
    unclear: listed.size - always.length,
    unlisted: [...failing].filter((t) => !covered.has(t) && !listed.has(t)).length,
    runsAfter: runs.filter((r) => r.fails.some((t) => covered.has(bare(t)) && !(r.other ?? []).includes(t))).length,
    followers: followers.size,
    failing: failing.size,
    others: [...failing].filter((t) => !covered.has(t)).length,
    runs: runs.filter((r) => r.fails.some((t) => covered.has(bare(t)))).length,
  };
}
