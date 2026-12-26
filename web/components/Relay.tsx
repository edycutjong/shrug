import type { ReactNode } from "react";

import { REPO, site } from "../lib/site";

const r = site.relay;
const ID = r.memory.slice(0, 8);

/** A quote with the memory's id cut short and marked, so that the eye can follow it down the page. */
function Quote({ children }: { children: string }) {
  const [before, after] = children.split(r.memory);
  return (
    <blockquote>
      &ldquo;{before}
      {after === undefined ? null : <><mark>{ID}</mark>…{after}</>}&rdquo;
    </blockquote>
  );
}

const STEPS: { who: string; at: string; did: ReactNode; quote?: string; meko?: [string, string] }[] = [
  {
    who: "Claude Code", at: "ticket 1",
    did: <>Writes a helper, <code>is_frozen()</code>. The maintainer corrects it: such helpers return <code>None</code> when the clock isn&rsquo;t frozen. The agent notes that down, for itself.</>,
    quote: r.saved, meko: ["Private memory", "memory_add"],
  },
  { who: "Maintainer", at: "says yes (a script)", did: <>Now <mark>{ID}</mark> is the team&rsquo;s decision.</>, meko: ["Shared memory", "memory_promote"] },
  {
    who: "Cursor", at: "ticket 2",
    did: <>Writes another helper, in a copy without the first one. Its ticket doesn&rsquo;t mention the decision. It finds it and follows it.</>,
    quote: `Used: ${r.followed[0]} … ${r.followed[1]}`, meko: ["Knowledge base, shared memory", "knowledgebase_search"],
  },
  {
    who: "Claude Code", at: "review",
    did: <>Holds Cursor&rsquo;s change against the team&rsquo;s rules in Meko and sends it back. The new test had the very fault this page is about:</>,
    quote: `… ${r.review[0]}`, meko: ["Knowledge base: the testing rules", "knowledgebase_search"],
  },
  { who: "Cursor", at: "fixes it", did: <>A second review says yes. Merged as <code>{r.merge}</code>.</> },
];

export function Relay() {
  return (
    <section className="band paper" id="relay">
      <div className="wide">
        <h2>One decision, from Claude Code to Cursor to main</h2>
        <p className="lede">
          The same memory carries what a team decides. Follow one record, <mark>{ID}</mark>, through two tools.
        </p>
        <p className="wire" aria-hidden="true">Meko</p>
        <ol className="relay">
          {STEPS.map((s) => (
            <li key={s.who + s.at}>
              <h3>{s.who} <span>{s.at}</span></h3>
              <div>
                <p>{s.did}</p>
                {s.quote ? <Quote>{s.quote}</Quote> : null}
              </div>
              {s.meko ? <p className="meko"><b>Meko: </b>{s.meko[0]} <code>{s.meko[1]}</code></p> : <p className="meko none" />}
            </li>
          ))}
        </ol>
        <p>
          With Meko the second agent followed the decision in <b>2&nbsp;of&nbsp;2</b> rounds, without it in <b>0&nbsp;of&nbsp;3</b> sessions.
        </p>
        <p className="fine">
          The agents&rsquo; words are real and unedited, cuts marked &ldquo;…&rdquo;. The maintainer&rsquo;s correction and yes came from a script, and main is our own
          copy of the library. Round 2 started clean: this record was withdrawn, and the same decision was shared
          again as <code>3450343b</code>.{" "}
          <a href={`${REPO}/blob/main/evidence/p1b/README.md#5-two-tickets-one-decision`}>Both rounds, every session</a>
        </p>
      </div>
    </section>
  );
}
