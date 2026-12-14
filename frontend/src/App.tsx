import { useEffect, useState } from "react";
import { api, type Agg, type Column, type Row } from "./api";
import { logout } from "./auth";
import { AggregateChart } from "./components/AggregateChart";
import { Assistant } from "./components/Assistant";

const AGGS: Agg[] = ["count", "sum", "mean", "median", "min", "max", "n_unique"];
const NUMERIC = /^(Int|UInt|Float|Decimal)/;

export default function App({ user }: { user: string }) {
  const [columns, setColumns] = useState<Column[]>([]);
  const [summary, setSummary] = useState<{ rows: number; columns: number }>();
  const [groupBy, setGroupBy] = useState("");
  const [metric, setMetric] = useState("");
  const [agg, setAgg] = useState<Agg>("count");
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api.columns().then((cols) => {
      setColumns(cols);
      setGroupBy(cols.find((c) => !NUMERIC.test(c.dtype))?.name ?? cols[0]?.name ?? "");
    });
    api.summary().then(setSummary);
  }, []);

  useEffect(() => {
    if (!groupBy) return;
    setError("");
    api.aggregate(groupBy, agg === "count" ? undefined : metric, agg)
      .then(setRows)
      .catch((e: Error) => setError(e.message));
  }, [groupBy, metric, agg]);

  const numeric = columns.filter((c) => NUMERIC.test(c.dtype));

  return (
    <div className="layout">
      <header>
        <h1>Analytics dashboard</h1>
        <span className="muted">{user}</span>
        <button onClick={logout}>Log out</button>
      </header>
      <main>
        <section className="kpis">
          <div className="kpi"><b>{summary?.rows.toLocaleString() ?? "…"}</b> rows</div>
          <div className="kpi"><b>{summary?.columns ?? "…"}</b> columns</div>
          <div className="kpi"><b>{numeric.length}</b> numeric</div>
        </section>
        <section className="controls">
          <label>Group by
            <select value={groupBy} onChange={(e) => setGroupBy(e.target.value)}>
              {columns.map((c) => <option key={c.name}>{c.name}</option>)}
            </select>
          </label>
          <label>Aggregation
            <select value={agg} onChange={(e) => setAgg(e.target.value as Agg)}>
              {AGGS.map((a) => <option key={a}>{a}</option>)}
            </select>
          </label>
          {agg !== "count" && (
            <label>Metric
              <select value={metric} onChange={(e) => setMetric(e.target.value)}>
                <option value="">choose…</option>
                {numeric.map((c) => <option key={c.name}>{c.name}</option>)}
              </select>
            </label>
          )}
          <button onClick={() => api.downloadReport(groupBy, metric || undefined, agg)}>
            Export PDF
          </button>
        </section>
        {error ? <p className="error">{error}</p> : <AggregateChart rows={rows} keyName={groupBy} />}
      </main>
      <Assistant />
    </div>
  );
}
