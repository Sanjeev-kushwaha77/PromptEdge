import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getStats, getEvents } from "../api";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from "recharts";

const ACTION_COLORS = {
  allow: "#22c55e",
  block: "#ef4444",
  tokenize: "#f59e0b",
  redact: "#8b5cf6",
  alert: "#ea580c",
};

const RISK_COLORS = {
  low: "#22c55e",
  medium: "#f59e0b",
  high: "#ef4444",
};

const ACTION_BADGE = {
  allow: "bg-success/20 text-success border-success/30",
  block: "bg-danger/20 text-danger border-danger/30",
  tokenize: "bg-warning/20 text-warning border-warning/30",
  redact: "bg-purple-500/20 text-purple-400 border-purple-500/30",
  alert: "bg-orange-500/20 text-orange-400 border-orange-500/30",
};

const RISK_BADGE = {
  low: "text-success",
  medium: "text-warning",
  high: "text-danger",
};

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [events, setEvents] = useState([]);
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [s, e] = await Promise.all([getStats(), getEvents({ limit: 5 })]);
        if (!active) return;
        setStats(s);
        setEvents(e);
        try {
          const h = await fetch("http://localhost:8000/health").then((r) => r.json());
          if (active) setHealth(h);
        } catch {}
      } catch (err) {
        if (active) setError(err.message || "Failed to load dashboard");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => { active = false; };
  }, []);

  if (loading) {
    return <div className="text-text-muted text-sm">Loading dashboard…</div>;
  }
  if (error) {
    return (
      <div className="text-danger text-sm bg-danger/10 border border-danger/30 rounded p-3">
        ⚠ {error}
      </div>
    );
  }

  const actionData = Object.entries(stats.by_action || {}).map(([k, v]) => ({
    name: k, value: v,
  }));
  const riskData = Object.entries(stats.by_risk_level || {}).map(([k, v]) => ({
    name: k, value: v,
  }));

  const cards = [
    { label: "Total Events", value: stats.total_events, accent: "text-accent-green", border: "border-l-accent-green" },
    { label: "Blocked", value: stats.by_action?.block || 0, accent: "text-danger", border: "border-l-danger" },
    { label: "Tokenized", value: stats.by_action?.tokenize || 0, accent: "text-warning", border: "border-l-warning" },
    { label: "Active Exceptions", value: stats.active_exceptions, accent: "text-accent-cyan", border: "border-l-accent-cyan" },
  ];

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-semibold">Dashboard</h1>
        <div className="text-xs font-mono text-text-muted">
          {health ? (
            <>
              <span className="text-success">●</span> API {health.status} · {health.environment} · v{health.version}
            </>
          ) : (
            <span className="text-danger">● API unreachable</span>
          )}
        </div>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
        {cards.map((c) => (
          <div
            key={c.label}
            className={`bg-bg-card border border-border-subtle ${c.border} border-l-4 rounded p-4`}
          >
            <div className="text-xs text-text-muted uppercase tracking-wide font-mono">
              {c.label}
            </div>
            <div className={`text-3xl font-bold mt-2 font-mono ${c.accent}`}>
              {c.value}
            </div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
        <div className="bg-bg-card border border-border-subtle rounded p-4">
          <div className="text-xs text-text-muted uppercase tracking-wide font-mono mb-3">
            Events by Action
          </div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={actionData}>
              <XAxis dataKey="name" stroke="#8b949e" fontSize={11} />
              <YAxis stroke="#8b949e" fontSize={11} allowDecimals={false} />
              <Tooltip
                contentStyle={{ background: "#161f2c", border: "1px solid #1f2d3d", borderRadius: 4 }}
                labelStyle={{ color: "#e6edf3" }}
              />
              <Bar dataKey="value" radius={[3, 3, 0, 0]}>
                {actionData.map((d) => (
                  <Cell key={d.name} fill={ACTION_COLORS[d.name] || "#00ff9f"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-bg-card border border-border-subtle rounded p-4">
          <div className="text-xs text-text-muted uppercase tracking-wide font-mono mb-3">
            Risk Distribution
          </div>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie
                data={riskData}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                outerRadius={70}
                label
              >
                {riskData.map((d) => (
                  <Cell key={d.name} fill={RISK_COLORS[d.name] || "#00b8d4"} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ background: "#161f2c", border: "1px solid #1f2d3d", borderRadius: 4 }}
                labelStyle={{ color: "#e6edf3" }}
              />
              <Legend wrapperStyle={{ fontSize: 11, color: "#8b949e" }} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recent events */}
      <div className="bg-bg-card border border-border-subtle rounded">
        <div className="flex items-center justify-between p-4 border-b border-border-subtle">
          <div className="text-xs text-text-muted uppercase tracking-wide font-mono">
            Recent Events
          </div>
          <Link to="/events" className="text-xs text-accent-cyan hover:text-accent-green font-mono">
            View all →
          </Link>
        </div>
        {events.length === 0 ? (
          <div className="p-4 text-text-muted text-sm">No events yet.</div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-xs text-text-muted uppercase font-mono border-b border-border-subtle">
                <th className="text-left py-2 px-4">Time</th>
                <th className="text-left py-2 px-4">Client</th>
                <th className="text-left py-2 px-4">Action</th>
                <th className="text-left py-2 px-4">Risk</th>
                <th className="text-left py-2 px-4">Rule</th>
              </tr>
            </thead>
            <tbody>
              {events.map((e) => (
                <tr key={e.id} className="border-b border-border-subtle/50 hover:bg-bg-elevated">
                  <td className="py-2 px-4 font-mono text-xs text-text-muted">
                    {new Date(e.timestamp).toLocaleTimeString()}
                  </td>
                  <td className="py-2 px-4 font-mono text-xs">
                    {e.client_id || "—"}
                  </td>
                  <td className="py-2 px-4">
                    <span
                      className={`text-xs px-2 py-0.5 border rounded font-mono ${
                        ACTION_BADGE[e.action] || "bg-bg-elevated text-text-muted"
                      }`}
                    >
                      {e.action}
                    </span>
                  </td>
                  <td className={`py-2 px-4 text-xs font-mono font-semibold ${RISK_BADGE[e.risk_level] || "text-text-muted"}`}>
                    {e.risk_level}
                  </td>
                  <td className="py-2 px-4 font-mono text-xs text-text-muted truncate max-w-[200px]">
                    {e.rules_applied || "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}