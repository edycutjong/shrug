import { site, type B1, type B2, type Example } from "../lib/site";

const REPO = "https://github.com/edycutjong/shrug/blob/main";
const percent = (n: number, of: number) => `${Math.round((100 * n) / of)}%`;

function Verdict({ title, e }: { title: string; e: Example }) {
  const cell = (name: string) => {
    const c = e.cells[name.toLowerCase()] as { failed?: number; runs?: number } | [number, number] | undefined;
    if (!c) return "not run";
    const [failed, runs] = Array.isArray(c) ? c : [c.failed ?? 0, c.runs ?? 0];
    return `${failed} of ${runs} failed`;
  };
  return (
    <article>
      <h3>{title}</h3>
      <p>{e.breaks || "A change that has nothing to do with the clock, while the known cause is active."}</p>
      <table className="four">
        <thead>
          <tr><th></th><th>cause present</th><th>cause absent</th></tr>
        </thead>
        <tbody>
          <tr><th scope="row">with the change</th><td>{cell("A")}</td><td>{cell("B")}</td></tr>
          <tr><th scope="row">without it</th><td>{cell("C")}</td><td>{cell("D")}</td></tr>
        </tbody>
      </table>
      <p className="word">{e.word === "not yours" ? "This failure is not yours." : "Yours."}</p>
      <p className="meta"><code>{e.test.replace("tests/", "")}</code>, one test. {e.why}</p>
    </article>
  );
}

export function Excuse() {
  const b3 = site.b3;
  if (!b3) return null;
  return (
    <section id="excuse">
      <h2>&ldquo;Not my change&rdquo;: prove it</h2>
      <p>
        An agent can check before it says so. <code>shrug excuse</code> replays the failing run with and without the change, with and
        without the known cause, 20 runs each (median time {b3.seconds} s over the {b3.replayed} verdicts that replayed). Two real
        verdicts from the benchmark:
      </p>
      <div className="pair">
        {b3.examples.innocent ? <Verdict title="An innocent change" e={b3.examples.innocent} /> : null}
        {b3.examples.broke ? <Verdict title="A real break" e={b3.examples.broke} /> : null}
      </div>
      <h3 className="tight">Breaks waved through, the number that matters</h3>
      <div className="scroll">
        <table>
          <thead>
            <tr><th>What decides</th><th>Waved a break through (of {b3.real} verdicts on changes written as breaks)</th><th>Blamed an innocent change (of {b3.innocent})</th><th>No answer (of {b3.verdicts})</th></tr>
          </thead>
          <tbody>
            {b3.arms.map((a) => (
              <tr key={a.arm} className={a.shrug ? "ours" : ""}>
                <th scope="row">{a.arm}</th>
                <td>{a.waved}</td>
                <td>{a.blamed}</td>
                <td>{a.unsure}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        Of the {b3.real} verdicts on breaks (5 changes written as breaks, 3 test orders each; one turned out to break nothing), Shrug said &ldquo;yours&rdquo; for {b3.yours.verdicts} (all from {b3.yours.changes} change), &ldquo;not yours&rdquo; for{" "}
        {b3.yours.waved}, and gave no answer for {b3.yours.unsure}.
      </p>
      {b3.waved.length ? (
        <details className="astable">
          <summary>Why {b3.yours.waved} slipped through</summary>
          <ul className="note">{b3.waved.map((w) => <li key={w.change}>{w.what}</li>)}</ul>
        </details>
      ) : null}
      <p className="note">
        {b3.changes + b3.skipped.length} changes to <code>freezegun</code> were chosen and committed before <code>excuse</code> ran on any of them;{" "}
        {b3.changes} were tried, in 3 orders each. {b3.skipped.join(" ")} <a href={`${REPO}/bench/b3/changes.py`}>The changes</a> · <a href={`${REPO}/bench/results/b3.jsonl`}>every verdict</a>
      </p>
    </section>
  );
}

function Find({ b1 }: { b1: B1 }) {
  return (
    <>
      <h3>Find the cause: how often a pile of runs names it</h3>
      <div className="scroll">
        <table>
          <thead>
            <tr><th>Project</th><th>Sorted by</th><th>3 runs, one agent</th><th>14 runs</th><th>20 runs</th><th>Wrong name at 20</th></tr>
          </thead>
          <tbody>
            {b1.cases.flatMap((c) =>
              (["cause", "name"] as const).map((rule) => {
                const at = (n: string) => c.rules[rule]?.[n];
                const share = (n: string, key: "right" | "wrong") => (at(n) ? percent(at(n)![key], b1.draws) : "–");
                return (
                  <tr key={`${c.case}-${rule}`} className={rule === "cause" ? "ours" : ""}>
                    <th scope="row">{c.case}{c.seen ? ` (rule ${c.seen} on it)` : ""}</th>
                    <td>{rule === "cause" ? "cause (Shrug)" : "test name"}</td>
                    <td>{share("3", "right")}</td>
                    <td>{share("14", "right")}</td>
                    <td>{share("20", "right")}</td>
                    <td>{share("20", "wrong")}</td>
                  </tr>
                );
              }),
            )}
          </tbody>
        </table>
      </div>
      <p>
        <b>Read this before the numbers:</b> the rule was developed on <code>freezegun</code>. On <code>odinweb</code> its first version named an innocent test: the failure came
        20 of 20 times with it and 20 of 20 without. The experiment refused it, and we changed the rule. The numbers here are the
        changed rule&rsquo;s. On the other three projects it named nothing, even with all 60 runs.
      </p>
      <p>
        <b>On projects it had never seen:</b> rule frozen, list written down first, then five projects from a public research list. It named a
        cause on one, <code>flask-multi-redis</code>, and the experiment proved it: 20 of 20 with it, 0 of 20 without. On the other four it
        named nothing.{" "}
        <a href={`${REPO}/bench/RESULTS.md#on-projects-the-rule-had-never-seen`}>All five</a>
      </p>
      <p>
        <b>Where the pool lost:</b> on <code>crom</code>, sorting by cause almost never names it (at best 3 of 900 drawn
        piles, and at one size 9 wrong names), while <code>detect-test-pollution</code> and a shortening script find a cause
        from one failing order. There, sorting by test name is ahead at 30 runs (8% against 0%).
      </p>
      <p className="note">
        Right means every test it names is part of a cause the paired experiment proved. {b1.draws} piles drawn from 60
        recorded runs for each line, all shuffled. They are not the 82 runs on the front page: drawn from those, 16 runs name the
        right file in 57% of piles. With fewer than 20 runs Shrug sometimes names a wrong one: at worst 14 of 900 piles, with
        12 runs of <code>freezegun</code>. One agent that pays for n runs itself gets the same numbers as a pool of n: the
        arithmetic is the same. <a href={`${REPO}/bench/results/b1-pool.json`}>Raw counts</a> ·{" "}
        <a href={`${REPO}/bench/RESULTS.md`}>every arm, losses included</a>
      </p>
    </>
  );
}

/** The benchmark's own column names, in words a reader knows. */
const PLAIN: Record<string, string> = {
  Arm: "The team's knowledge",
  "S1 same condition": "Same failure again: cause named",
  "S2 other name": "Guilty file renamed: cause named",
  "S3 pasted log": "Only a pasted log: cause named",
  "All: named": "Cause named, all three",
  "and shown with a command": "Cause named and shown with a command",
  "Sessions with a rule break": "Sessions that broke a team testing rule",
};
const bare = (text: string) => text.replace(/\*\*/g, "");

function Grid({ head, rows }: { head: string[]; rows: (string | number)[][] }) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>{head.map((h) => <th key={h}>{h}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={String(r[0])} className={String(r[0]).includes("Meko on") ? "ours" : ""}>
              <th scope="row">{bare(String(r[0]))}</th>
              {r.slice(1).map((c, i) => <td key={head[i + 1]}>{c}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Next({ b2 }: { b2: B2 }) {
  const look = b2.lookup;
  return (
    <>
      <h3>The next agent: {b2.sessions} real sessions, three arms</h3>
      <p>
        Same ticket, same model ({b2.models.join(", ")}), at most three test runs. One arm has no team memory, one has the
        same causes and rules in a file committed to git, one has Meko (the open-source server, run locally).
      </p>
      <Grid head={b2.head.map((h) => PLAIN[h] ?? h)} rows={b2.rows} />
      <p>
        <b>Where Meko lost:</b> the file in git named the cause more often (12 against 11 of 16), broke fewer rules, used
        fewer tokens and was quicker. Meko led on showing the cause with a command (8 against 7) and when the guilty file
        was split and renamed (1 of 4 against 0 of 4; with no memory also 1 of 4), each by one session. The answer itself cost
        241 and 293 tokens; our target was 150, so we missed it.
      </p>
      <p className="note">
        <a href={`${REPO}/bench/results/b2.json`}>Every session and its cause line</a> ·{" "}
        <a href={`${REPO}/bench/b2/run.py`}>how they were run</a>
      </p>
      <h3>Finding the right cause from the failure alone: search compared</h3>
      <p>
        Without a maintainer&rsquo;s sentence, Meko&rsquo;s search lost to PostgreSQL full-text search on these texts; with one it was ahead. So we
        claim nothing from finding by meaning.
      </p>
      <Grid head={look.head} rows={look.rows} />
      <p className="note">
        Four known causes to choose from here; the sessions above had two. The table that matches the pattern on the run card, with no search at all, finds {look["plain table S1"]} while the
        names are unchanged and {look["plain table S2"]} after the guilty file is renamed. It can&rsquo;t be asked about a
        pasted log. For {look.unknown} failures that no cause explains, both searches still return something, which is why
        nothing is believed until <code>shrug check</code> has replayed it.{" "}
        <a href={`${REPO}/bench/results/b2-lookup.json`}>Every query and answer</a>
      </p>
    </>
  );
}

/** The pull request's own words for the limits: 16 times before, 32 times after. */
const OWN: Record<string, string> = { "old 0.5": "before their fix, half a CPU", "new 0.5": "after their fix, half a CPU", "new 0.25": "after their fix, a quarter of a CPU" };

function Own() {
  return (
    <>
      <h3>We tried it on one of Meko&rsquo;s own flaky tests</h3>
      <p>
        A timing test in Meko failed on <code>main</code> in November; the same commit passed it in other jobs. The maintainers fixed it and
        wrote down why: its limit left room for only 2 times noise (<a href="https://github.com/yugabyte/meko/pull/549">pull request #549</a>).
        We tried one guess of our own at what can make such noise: a limit on CPU time, as containers often have.
      </p>
      <div className="scroll">
        <table>
          <thead>
            <tr><th>Meko&rsquo;s test</th><th>With the CPU limit</th><th>Without it</th></tr>
          </thead>
          <tbody>
            {site.own.map((r) => (
              <tr key={`${r.test}-${r.cpus}`}>
                <th scope="row">{OWN[`${r.test} ${r.cpus}`]}</th>
                <td>{r.with} of {r.runs} failed</td>
                <td>{r.without} of {r.runs} failed</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>With their fix the test did not fail in 20 runs at half a CPU, and failed in all 20 at a quarter.</p>
      <p className="note">
        This is not the failure they saw: in their job one input went over the limit, here it never did and others did. That their CI had
        a CPU limit is not shown, and we built the test without Go&rsquo;s race detector, which their runs use. The pool did not find this:
        Shrug records pytest only, and this is a Go test. <a href={`${REPO}/bench/RESULTS.md#one-of-mekos-own-flaky-tests`}>Every run, and how to repeat it</a>
      </p>
    </>
  );
}

export function Benchmarks() {
  return (
    <section id="proof">
      <h2>What it is worth</h2>
      {site.b2 ? <Next b2={site.b2} /> : null}
      {site.b1 ? <Find b1={site.b1} /> : null}
      <Own />
      {!site.b1 ? <p>The benchmarks are running. Nothing is shown before it is measured.</p> : null}
    </section>
  );
}
