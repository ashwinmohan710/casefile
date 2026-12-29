import { useEffect, useMemo, useRef, useState } from "react";
import { Alert, Case, exe } from "./api";
import { buildTree, Node, prune } from "./tree";

const RANK: Record<string, number> = { informational: 0, low: 1, medium: 2, high: 3, critical: 4 };

export default function Desk({ file, focus }: { file: Case; focus: number | null }) {
  const byEvent = useMemo(() => {
    const map = new Map<number, Alert[]>();
    file.alerts.forEach((a) => a.events.forEach((n) => map.set(n, [...(map.get(n) ?? []), a])));
    map.forEach((list) => list.sort((a, b) => Number(b.on_target) - Number(a.on_target) || RANK[b.level] - RANK[a.level]));
    return map;
  }, [file]);
  // Start on the process the right rules point at, or failing that the loudest one.
  const worst = useMemo(() => {
    const score = (n: number) => byEvent.get(n)!.reduce((s, a) => s + (a.on_target ? 100 : 0) + RANK[a.level], 0);
    return [...byEvent.keys()].sort((a, b) => score(b) - score(a))[0] ?? 0;
  }, [byEvent]);
  const [selected, setSelected] = useState(focus ?? worst);
  const [onlyFlagged, setOnlyFlagged] = useState(file.events.length > 30 && byEvent.size > 0);
  const storage = `casefile:${file.id}`;
  const [pins, setPins] = useState<number[]>(() => JSON.parse(localStorage.getItem(storage) ?? "[]"));
  const chosen = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    localStorage.setItem(storage, JSON.stringify(pins));
  }, [storage, pins]);
  // Braces matter: scrollIntoView can return a promise, which React would treat as a cleanup function.
  useEffect(() => {
    chosen.current?.scrollIntoView({ block: "nearest" });
  }, [onlyFlagged]);

  const roots = useMemo(() => {
    const all = buildTree(file.events);
    return onlyFlagged ? prune(all, new Set([...byEvent.keys(), selected])) : all;
  }, [file, onlyFlagged, byEvent]);

  const render = (nodes: Node[]) => (
    <ul>
      {nodes.map((node) => {
        const alerts = node.index === null ? [] : (byEvent.get(node.index) ?? []);
        const hot = alerts.some((a) => a.on_target) ? "hit" : alerts.length ? "flag" : "";
        return (
          <li key={node.key}>
            {node.index === null ? (
              <span className="ghost">{node.name} (already running)</span>
            ) : (
              <button
                ref={node.index === selected ? chosen : undefined}
                className={`node ${hot} ${node.index === selected ? "on" : ""}`}
                onClick={() => setSelected(node.index!)}
              >
                <b>{node.name}</b>
                <span>{file.events[node.index].CommandLine}</span>
                {alerts.length > 0 && <em>{alerts.length}</em>}
              </button>
            )}
            {node.children.length > 0 && render(node.children)}
          </li>
        );
      })}
    </ul>
  );

  const event = file.events[selected];
  const alerts = byEvent.get(selected) ?? [];
  const pinned = pins.includes(selected);

  return (
    <>
      <main>
        <h2>{file.title}</h2>
        <p className="about">{file.description}</p>
        <p className="tags">
          <span>{file.tactic}</span>
          {file.techniques.map((t) => (
            <span key={t}>{t}</span>
          ))}
        </p>
        <div className="treehead">
          <h3>Process tree</h3>
          <span className="key">
            <i className="hit" /> matches the technique <i className="flag" /> other rule
          </span>
          <label>
            <input type="checkbox" checked={onlyFlagged} onChange={(e) => setOnlyFlagged(e.target.checked)} /> Flagged branches
            only
          </label>
        </div>
        {byEvent.size === 0 && <p className="quiet">No public rule fired on this recording. Try writing one on the rule bench.</p>}
        <div className="tree">{render(roots)}</div>
        {pins.length > 0 && (
          <div className="board">
            <h3>Evidence board</h3>
            {pins.map((n) => (
              <button key={n} className="note" onClick={() => setSelected(n)}>
                <b>{exe(file.events[n]?.Image)}</b>
                <span>{file.events[n]?.time}</span>
              </button>
            ))}
          </div>
        )}
      </main>
      {event && (
        <section className="evidence">
          <h3>{exe(event.Image)}</h3>
          <button className="pin" onClick={() => setPins(pinned ? pins.filter((p) => p !== selected) : [...pins, selected])}>
            {pinned ? "Unpin" : "Pin as evidence"}
          </button>
          <pre>{event.CommandLine}</pre>
          <dl>
            <dt>Started by</dt>
            <dd>{event.ParentImage}</dd>
            <dt>User</dt>
            <dd>{event.User}</dd>
            <dt>Privilege</dt>
            <dd>{event.IntegrityLevel}</dd>
            <dt>Time</dt>
            <dd>{event.time}</dd>
            <dt>Then</dt>
            <dd>
              {event.connections} network connections, {event.files_written} files written, {event.registry_writes} registry
              writes
            </dd>
          </dl>
          <h4>{alerts.length ? "Rules that fired here" : "No rule fired on this process"}</h4>
          {alerts.map((a) => (
            <div key={a.rule} className={a.on_target ? "rule hit" : "rule"}>
              <span>{a.title}</span>
              <small>
                {a.level} {a.techniques.join(" ")}
              </small>
            </div>
          ))}
        </section>
      )}
    </>
  );
}
