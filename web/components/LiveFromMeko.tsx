"use client";

import { useState } from "react";

type Answer = { ok: true; where: string; readAt: string; causes: { id: string; text: string }[] };
type State = "idle" | "asking" | "away" | Answer;

export function LiveFromMeko({ savedOn, saved }: { savedOn: string; saved: string }) {
  const [state, setState] = useState<State>("idle");

  const ask = async () => {
    setState("asking");
    try {
      const r = await fetch("/api/meko", { signal: AbortSignal.timeout(8000) });
      const answer = (await r.json()) as Answer | { ok: false };
      setState(answer.ok ? answer : "away");
    } catch {
      setState("away");
    }
  };

  return (
    <div className="live">
      <button type="button" className="quiet" onClick={ask} disabled={state === "asking"}>
        {state === "asking" ? "Asking Meko Cloud…" : "Ask Meko which causes are approved"}
      </button>
      <div aria-live="polite">
        {state === "away" ? (
          <>
            <p><b>Meko isn&rsquo;t answering right now.</b> What you see below was saved on {savedOn}.</p>
            <pre>{saved}</pre>
          </>
        ) : null}
        {typeof state === "object" ? (
          <>
            <p className="meta">
              Read from {state.where} at {state.readAt.slice(0, 16).replace("T", " ")} UTC. The server keeps an answer for
              six hours.
            </p>
            {state.causes.length === 0 ? <p>No cause is approved at the moment.</p> : null}
            {state.causes.map((c) => (
              <pre key={c.id}>{`shared entry ${c.id}\n\n${c.text}`}</pre>
            ))}
          </>
        ) : null}
      </div>
    </div>
  );
}
