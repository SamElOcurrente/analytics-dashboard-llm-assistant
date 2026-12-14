import { token } from "./auth";

export type Column = { name: string; dtype: string; nulls: number; n_unique: number; example: string | null };
export type Row = Record<string, string | number | null>;
export type Agg = "count" | "sum" | "mean" | "median" | "min" | "max" | "n_unique";
export type ChatMessage = { role: "user" | "assistant"; content: string };
export type AssistantReply = { answer: string; tool_calls: { tool: string; args: object }[] };

function headers(): HeadersInit {
  const t = token();
  return t ? { Authorization: `Bearer ${t}` } : {};
}

async function get<T>(path: string, params: Record<string, string | undefined> = {}): Promise<T> {
  const qs = new URLSearchParams(
    Object.entries(params).filter((e): e is [string, string] => e[1] !== undefined && e[1] !== ""),
  );
  const res = await fetch(`/api/${path}?${qs}`, { headers: headers() });
  if (!res.ok) throw new Error((await res.json()).detail ?? res.statusText);
  return res.json();
}

export const api = {
  columns: () => get<Column[]>("columns"),
  summary: () => get<{ rows: number; columns: number }>("summary"),
  aggregate: (group_by: string, metric?: string, agg: Agg = "count") =>
    get<Row[]>("aggregate", { group_by, metric, agg }),
  timeseries: (date_column: string, metric?: string, agg: Agg = "count") =>
    get<{ period: string; value: number }[]>("timeseries", { date_column, metric, agg }),
  async ask(question: string, history: ChatMessage[]): Promise<AssistantReply> {
    const res = await fetch("/api/assistant", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...headers() },
      body: JSON.stringify({ question, history }),
    });
    if (!res.ok) throw new Error(res.statusText);
    return res.json();
  },
  async downloadReport(group_by: string, metric?: string, agg: Agg = "count") {
    const qs = new URLSearchParams({ group_by, agg, ...(metric ? { metric } : {}) });
    const res = await fetch(`/api/report.pdf?${qs}`, { headers: headers() });
    if (!res.ok) throw new Error(res.statusText);
    const url = URL.createObjectURL(await res.blob());
    Object.assign(document.createElement("a"), { href: url, download: "report.pdf" }).click();
    URL.revokeObjectURL(url);
  },
};
