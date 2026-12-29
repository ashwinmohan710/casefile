import { useEffect, useMemo, useState } from "react";
import { call, Case, Row, STAMP, Summary, Verdict } from "./api";
import Bench from "./Bench";
import Desk from "./Desk";

export default function App() {
  const [rows, setRows] = useState<Row[]>([]);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [open, setOpen] = useState<string>("");
  const [current, setCurrent] = useState<Case | null>(null);
  const [filter, setFilter] = useState<Verdict | "all">("all");
  const [tactic, setTactic] = useState("all");
  const [bench, setBench] = useState(false);
  const [focus, setFocus] = useState<number | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    call<{ summary: Summary; cases: Row[] }>("/api/cases")
      .then((data) => {
        setRows(data.cases);
        setSummary(data.summary);
        const first = data.cases.find((c) => c.id === "empire_schtasks_creation_execution_elevated_user") ?? data.cases[0];
        setOpen(first.id);
      })
      .catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (!open) return;
    let live = true;
    call<Case>(`/api/cases/${encodeURIComponent(open)}`)
      .then((c) => live && setCurrent(c))
      .catch((e) => live && setError(e.message));
    return () => {
      live = false;
    };
  }, [open]);

  const tactics = useMemo(() => [...new Set(rows.map((r) => r.tactic))].sort(), [rows]);
  const shown = rows.filter((r) => (filter === "all" || r.verdict === filter) && (tactic === "all" || r.tactic === tactic));
  const count = (v: Verdict) => rows.filter((r) => r.verdict === v).length;

  return (
    <>
      <header>
        <h1>CASEFILE</h1>
        {summary && (
          <p>
            {summary.recordings} recorded attacks, {summary.rules.toLocaleString()} public Sigma rules. The right technique was
            caught in <b>{summary.right}</b>.
          </p>
        )}
        <button className={bench ? "tab on" : "tab"} onClick={() => setBench(!bench)}>
          {bench ? "Back to the case" : "Rule bench"}
        </button>
      </header>
      {error && <p className="error">{error}</p>}
      <div className="layout">
        <aside>
          <div className="filters">
            {(["all", "caught", "off-target", "missed"] as const).map((v) => (
              <button key={v} className={filter === v ? "on" : ""} onClick={() => setFilter(v)}>
                {v === "all" ? `All ${rows.length}` : `${STAMP[v]} ${count(v)}`}
              </button>
            ))}
            <select value={tactic} onChange={(e) => setTactic(e.target.value)} aria-label="Attack stage">
              <option value="all">Every attack stage</option>
              {tactics.map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
          </div>
          <ul>
            {shown.map((r) => (
              <li key={r.id}>
                <button
                  className={r.id === open ? "folder on" : "folder"}
                  onClick={() => {
                    setOpen(r.id);
                    setFocus(null);
                    setBench(false);
                  }}
                >
                  <span>{r.title}</span>
                  <small>
                    <i className={`stamp ${r.verdict}`}>{STAMP[r.verdict]}</i>
                    {r.processes} {r.processes === 1 ? "process" : "processes"}
                  </small>
                </button>
              </li>
            ))}
            {shown.length === 0 && <li className="quiet">No recordings match those filters.</li>}
          </ul>
        </aside>
        <div hidden={!bench} className="benchwrap">
          <Bench
            openCase={(id, n) => {
              setOpen(id);
              setFocus(n);
              setBench(false);
            }}
          />
        </div>
        {!bench && current && <Desk key={`${current.id}:${focus}`} file={current} focus={focus} />}
      </div>
    </>
  );
}
