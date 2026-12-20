import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { EmptyState, ErrorState, LoadingState } from "../components/StateViews.jsx";
import { count, money, monthLabel } from "../format.js";
import { useCostSummary } from "../hooks/useCostSummary.js";

function Kpi({ label, value, sub, later }) {
  return (
    <div className={`kpi${later ? " later" : ""}`}>
      <div className="kpi-label">{label}</div>
      <div className="kpi-value">{value}</div>
      {sub && <div className="kpi-sub">{sub}</div>}
    </div>
  );
}

function CostTrend({ daily }) {
  if (!daily || daily.length === 0) return <p className="muted">No daily data for this period.</p>;
  return (
    <div style={{ width: "100%", height: 300 }}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={daily} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
          <CartesianGrid stroke="#243252" strokeDasharray="3 3" />
          <XAxis
            dataKey="date"
            stroke="#9db0d0"
            tick={{ fontSize: 12 }}
            tickFormatter={monthLabel}
            minTickGap={56}
          />
          <YAxis
            stroke="#9db0d0"
            tick={{ fontSize: 12 }}
            tickFormatter={(value) => `$${value}`}
            width={60}
          />
          <Tooltip
            contentStyle={{ background: "#111a2e", border: "1px solid #243252", borderRadius: 8 }}
            labelStyle={{ color: "#9db0d0" }}
            formatter={(value) => [money(value), "Daily cost"]}
          />
          <Line
            type="monotone"
            dataKey="cost_usd"
            stroke="#5aa7ff"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

function ServiceBreakdown({ rows }) {
  if (!rows || rows.length === 0) return <p className="muted">There is no cost in this period.</p>;
  return (
    <div>
      {rows.map((row) => (
        <div className="bar-row" key={row.service}>
          <span>{row.service}</span>
          <div className="bar-track" aria-hidden="true">
            <div className="bar-fill" style={{ width: `${Math.min(100, Number(row.share_pct))}%` }} />
          </div>
          <span className="bar-values">
            {money(row.total_cost_usd)} · {Number(row.share_pct).toFixed(1)}%
          </span>
        </div>
      ))}
    </div>
  );
}

export default function Overview({ goTo }) {
  const summary = useCostSummary();

  let body;
  if (summary.phase === "loading") {
    body = <LoadingState label="Loading the cost summary..." />;
  } else if (summary.phase === "empty") {
    body = <EmptyState onAction={() => goTo && goTo("upload")} />;
  } else if (summary.phase === "error") {
    body = <ErrorState error={summary.error} onRetry={summary.reload} />;
  } else {
    const data = summary.data;
    const top = data.service_breakdown && data.service_breakdown[0];
    body = (
      <>
        <p className="muted">
          Dataset <strong>{data.dataset_id}</strong> · {data.start_date} to {data.end_date} ·{" "}
          {count(data.n_days)} days
          {data.dataset_type === "synthetic_simulation" ? " · simulated data" : ""}
        </p>

        <div className="kpi-grid">
          <Kpi label="Total cost" value={money(data.total_cost_usd)} sub={`${count(data.n_days)} days`} />
          <Kpi label="Daily average" value={money(data.daily_average_usd)} sub="per calendar day" />
          <Kpi
            label="Top service"
            value={top ? top.service : "-"}
            sub={top ? `${money(top.total_cost_usd)} · ${Number(top.share_pct).toFixed(1)}%` : "no cost in this period"}
          />
          <Kpi label="Anomalies" value="Not available yet" sub="Planned for Step 8" later />
          <Kpi label="Forecast error" value="Not available yet" sub="Planned for Step 7D" later />
        </div>

        <div className="panel">
          <h2>Daily cost trend</h2>
          <CostTrend daily={data.daily_costs} />
        </div>

        <div className="panel">
          <h2>Cost by service</h2>
          <ServiceBreakdown rows={data.service_breakdown} />
        </div>

        <div className="panel">
          <h2>Latest anomaly alerts</h2>
          <span className="tag later">Not available yet</span>
          <p className="muted" style={{ margin: 0 }}>
            Anomaly detection is planned for Step 8. No alerts are shown until the backend provides them.
          </p>
        </div>
      </>
    );
  }

  return (
    <section>
      <h1>Overview</h1>
      <p className="subtitle">Total cost, daily average, service breakdown and the daily cost trend.</p>
      {body}
    </section>
  );
}