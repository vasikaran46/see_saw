import {
  CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'

interface ChartMetric {
  time: string
  cpu_percent: number | null
  memory_mb: number | null
  p95_latency_ms: number | null
}

export default function MetricsHistoryChart({ data }: { data: ChartMetric[] }) {
  return <div className="chart-wrap"><ResponsiveContainer width="100%" height="100%">
    <LineChart data={data} margin={{ top: 16, right: 20, bottom: 4, left: 0 }}>
      <CartesianGrid stroke="#202936" strokeDasharray="3 3" />
      <XAxis dataKey="time" tick={{ fill: '#8793a5', fontSize: 10 }} minTickGap={30} />
      <YAxis yAxisId="left" tick={{ fill: '#8793a5', fontSize: 10 }} />
      <YAxis yAxisId="right" orientation="right" tick={{ fill: '#8793a5', fontSize: 10 }} />
      <Tooltip contentStyle={{ background: '#101620', border: '1px solid #202936', borderRadius: 6 }} labelStyle={{ color: '#dce4ef' }} />
      <Line yAxisId="left" type="monotone" dataKey="cpu_percent" name="CPU %" stroke="#4d86ff" dot={false} connectNulls />
      <Line yAxisId="right" type="monotone" dataKey="memory_mb" name="Memory MB" stroke="#34d399" dot={false} connectNulls />
      <Line yAxisId="right" type="monotone" dataKey="p95_latency_ms" name="P95 latency ms" stroke="#fbbf24" dot={false} connectNulls />
    </LineChart>
  </ResponsiveContainer></div>
}
