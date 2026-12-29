export type Verdict = "caught" | "off-target" | "missed";
export type Row = {
  id: string;
  title: string;
  tactic: string;
  techniques: string[];
  processes: number;
  rules_fired: number;
  verdict: Verdict;
};
export type Summary = { recordings: number; right: number; any_alert: number; events: number; rules: number; rules_skipped: number };
export type Process = {
  Image?: string;
  CommandLine?: string;
  ParentImage?: string;
  ParentCommandLine?: string;
  User?: string;
  IntegrityLevel?: string;
  CurrentDirectory?: string;
  Hashes?: string;
  ProcessGuid?: string;
  ParentProcessGuid?: string;
  time: string;
  host: string;
  connections: number;
  files_written: number;
  registry_writes: number;
};
export type Alert = { rule: string; title: string; level: string; techniques: string[]; events: number[]; on_target: boolean };
export type Case = { id: string; title: string; description: string; tactic: string; techniques: string[]; events: Process[]; alerts: Alert[] };
export type Hunt = {
  title: string;
  query: string;
  techniques: string[];
  targets: number;
  caught: number;
  missed: string[];
  other: number;
  hits: { id: string; title: string; events: number[]; target: boolean }[];
};

export async function call<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : undefined);
  if (!response.ok) {
    const detail = (await response.json().catch(() => null))?.detail;
    throw new Error(typeof detail === "string" ? detail : `Request failed (${response.status})`);
  }
  return response.json();
}

export const exe = (path?: string) => path?.split("\\").pop() || "unknown";
export const STAMP = { caught: "Caught", "off-target": "Off target", missed: "Missed" } as const;
