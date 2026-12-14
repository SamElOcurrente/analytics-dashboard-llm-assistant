import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { Row } from "../api";

export function AggregateChart({ rows, keyName }: { rows: Row[]; keyName: string }) {
  return (
    <ResponsiveContainer width="100%" height={320}>
      <BarChart data={rows} margin={{ top: 8, right: 16, bottom: 40, left: 8 }}>
        <CartesianGrid strokeDasharray="3 3" vertical={false} />
        <XAxis dataKey={keyName} angle={-30} textAnchor="end" interval={0} height={60} />
        <YAxis />
        <Tooltip />
        <Bar dataKey="value" fill="#3b6ea5" radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}
