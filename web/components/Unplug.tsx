"use client";

import { useState } from "react";

/** The five steps for a phone, where the picture's words would be too small. */
const STEPS: [name: string, parts: [string, string][], left: string][] = [
  ["Shrug", [["Conversations", "every run, and the agent’s words"]], "Tests run. Shrugs are kept, and nobody hears of them."],
  ["Pool", [["Conversations", "read back, all agents together"], ["Self-learning", "failures nobody could explain yet"]], "No pile."],
  ["Prove", [["Artifacts", "the case file, versioned"], ["Private memory", "guesses, not shared yet"]], "No proof."],
  ["Approve", [["Shared memory", "the approved cause"], ["Knowledge base", "the cause again, the team’s rules"]], "Nothing to sign."],
  ["Know", [["Shared memory", "searched when a test fails"], ["Artifacts", "the command to check it"]], "“… you are on your own for this run.”"],
];

export function Unplug({ children }: { children: React.ReactNode }) {
  const [on, setOn] = useState(true);
  return (
    <div className={on ? "unplug" : "unplug off"}>
      <div className="plug">
        <div>{children}</div>
        <button type="button" className={on ? "primary" : "quiet"} onClick={() => setOn(!on)}>
          {on ? "Unplug Meko" : "Plug it in again"}
        </button>
      </div>
      <div className="plan" aria-live="polite">
        {/* eslint-disable @next/next/no-img-element -- already lossless and small, and they must stay sharp */}
        <img
          src="/plan-with.png"
          width={2400}
          height={1401}
          loading="lazy"
          aria-hidden={!on}
          alt="A street with three blocks: the agents, the maintainer, the next agent. Six parts of Meko run under it as pipes and are the only link between them: conversations, self-learning, private memory, shared memory, knowledge base, artifacts."
        />
        <img
          src="/plan-without.png"
          width={2400}
          height={1401}
          loading="lazy"
          aria-hidden={on}
          className="over"
          alt="The same street without Meko. The pipes are greyed out. Tests still run and shrugs are kept, but Pool, Prove, Approve and Know are struck out."
        />
        {/* eslint-enable @next/next/no-img-element */}
      </div>
      <ol className="parts">
        {STEPS.map(([name, parts, left], i) => (
          <li key={name} className={!on && i ? "gone" : ""}>
            <b><span>{i + 1}</span> {name}</b>
            {on ? parts.map(([part, job]) => <p key={part}><strong>{part}</strong> {job}</p>) : <p>{left}</p>}
          </li>
        ))}
      </ol>
    </div>
  );
}
