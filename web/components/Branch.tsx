/** Two streets of a git history. The notes file stands on the main street, after the turn-off; Meko runs under both. */
export function Branch() {
  return (
    <svg
      className="branch"
      viewBox="0 0 560 384"
      role="img"
      aria-label="The main branch as a street. A side street, the agent's branch, turns off before the notes file is updated, so the update is not on it. Meko runs as a pipe under both streets and reaches both."
    >
      <path d="M262,330 V140" stroke="var(--ink)" strokeWidth="9" />
      <g fill="none" strokeLinecap="round">
        <path d="M-20,100 H580" stroke="var(--rule)" strokeWidth="49" />
        <path d="M40,100 C130,100 110,226 214,226 H580" stroke="var(--rule)" strokeWidth="49" />
        <path d="M-20,100 H580" stroke="var(--bg)" strokeWidth="46" />
        <path d="M40,100 C130,100 110,226 214,226 H580" stroke="var(--bg)" strokeWidth="46" />
      </g>
      <text x="22" y="107" className="street">MAIN</text>
      <text x="306" y="233" className="street">BRANCH</text>
      <rect x="316" y="22" width="204" height="42" rx="3" fill="var(--card)" stroke="var(--ink)" strokeWidth="2.5" />
      <text x="418" y="50" textAnchor="middle" className="tag">notes file, updated</text>
      <path d="M418,64 V100" stroke="var(--ink)" strokeWidth="2.5" />
      <circle cx="418" cy="100" r="9" fill="var(--ink)" />
      <text x="6" y="172" className="tag dim">cut off</text>
      <text x="6" y="195" className="tag dim">earlier</text>
      <g fill="none" stroke="var(--ink)">
        <path d="M-20,350 H580" strokeWidth="62" />
        <path d="M506,330 V258" strokeWidth="9" />
        <path d="M250,146 L262,128 L274,146 M494,272 L506,254 L518,272" strokeWidth="7" strokeLinejoin="round" strokeLinecap="round" />
      </g>
      <text x="22" y="359" className="pipe">Meko, under every branch</text>
    </svg>
  );
}
