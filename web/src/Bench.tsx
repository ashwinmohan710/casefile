import { useState } from "react";
import { call, Hunt } from "./api";

const STARTER = `title: Scheduled task created from the command line
tags:
  - attack.t1053.005
logsource:
  category: process_creation
  product: windows
detection:
  selection:
    Image|endswith: '\\schtasks.exe'
    CommandLine|contains: '/create'
  condition: selection
level: medium
`;

export default function Bench({ openCase }: { openCase: (id: string, n: number) => void }) {
  const [rule, setRule] = useState(STARTER);
  const [result, setResult] = useState<Hunt | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function run() {
    setBusy(true);
    setError("");
    try {
      setResult(await call<Hunt>("/api/hunt", { rule }));
    } catch (e) {
      setResult(null);
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="bench">
      <div>
        <h2>Write a detection, run it on every recording</h2>
        <textarea value={rule} onChange={(e) => setRule(e.target.value)} spellCheck={false} aria-label="Sigma rule" />
        <button className="run" disabled={busy} onClick={run}>
          {busy ? "Searching..." : "Run rule"}
        </button>
        {error && <p className="error">{error}</p>}
      </div>
      <div>
        {!result && <p className="quiet">The attack.tXXXX tag decides which recordings this rule is meant to catch.</p>}
        {result && (
          <>
            <div className="score">
              <div>
                <strong>
                  {result.caught}/{result.targets}
                </strong>
                <span>target recordings caught</span>
              </div>
              <div className="warn">
                <strong>{result.other}</strong>
                <span>other recordings flagged</span>
              </div>
            </div>
            {result.targets === 0 && <p className="quiet">No recording is labelled with that technique, so there is nothing to catch.</p>}
            <ul className="hits">
              {result.hits.map((h) => (
                <li key={h.id}>
                  <button onClick={() => openCase(h.id, h.events[0])}>
                    <i className={`stamp ${h.target ? "caught" : "off-target"}`}>{h.target ? "Target" : "Other"}</i>
                    <span>{h.title}</span>
                    <small>{h.events.length} matching</small>
                  </button>
                </li>
              ))}
            </ul>
            <details>
              <summary>Search query sent to OpenSearch</summary>
              <pre>{result.query}</pre>
            </details>
          </>
        )}
      </div>
    </div>
  );
}
