
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Activity,
  ShieldAlert,
  Zap,
  KeyRound,
  ArrowRight,
  Clock,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Server,
  Database,
  Cpu,
  RefreshCw,
  TrendingUp,
} from "lucide-react";
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  Legend,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";
import { getStats, getEvents, getTimeline, getTopRules } from "../api";

// Count-up animation for KPI values
function useCountUp(target, duration = 800) {
  const [value, setValue] = useState(0);

  useEffect(() => {
    if (typeof target !== "number" || target === 0) {
      setValue(target || 0);
      return;
    }

    const startTime = performance.now();
    let raf;

    const tick = (now) => {
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);

      setValue(Math.round(target * eased));

      if (progress < 1) {
        raf = requestAnimationFrame(tick);
      }
    };

    raf = requestAnimationFrame(tick);

    return () => cancelAnimationFrame(raf);
  }, [target, duration]);

  return value;
}

const ACTION_COLORS = {
  allow: "#34D399",
  block: "#FF6268",
  tokenize: "#F2B84B",
  redact: "#A78BFA",
  alert: "#FB923C",
};

const RISK_COLORS = {
  low: "#34D399",
  medium: "#F2B84B",
  high: "#FF6268",
};

const ACTION_BADGE = {
  allow: "bg-success/15 text-success border-success/30",
  block: "bg-danger/15 text-danger border-danger/30",
  tokenize: "bg-warning/15 text-warning border-warning/30",
  redact: "bg-purple-500/15 text-purple-400 border-purple-500/30",
  alert: "bg-orange-500/15 text-orange-400 border-orange-500/30",
};

const RISK_BADGE = {
  low: "text-success",
  medium: "text-warning",
  high: "text-danger",
};

const ACTION_ORDER = ["allow", "block", "tokenize", "redact", "alert"];
const RISK_ORDER = ["low", "medium", "high"];

function KpiCard({ label, sublabel, value, icon: Icon, color, to, onClick }) {
  const navigate = useNavigate();
  const animatedValue = useCountUp(value);

  const handle = () => {
    if (onClick) onClick();
    else if (to) navigate(to);
  };

  return (
    <button
      onClick={handle}
      className="group text-left bg-bg-surface border border-border-subtle hover:border-border-strong rounded-lg p-4 transition-all duration-150 hover:shadow-card relative overflow-hidden"
    >
      <div
        className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-250 pointer-events-none"
        style={{
          background: `radial-gradient(circle at top right, ${color}15 0%, transparent 60%)`,
        }}
      />

      <div className="relative">
        <div className="flex items-center justify-between mb-2">
          <div className="text-[10px] text-text-muted uppercase tracking-wider font-mono font-semibold">
            {label}
          </div>

          <div
            className="w-7 h-7 rounded-md flex items-center justify-center"
            style={{
              background: `${color}20`,
              border: `1px solid ${color}40`,
            }}
          >
            <Icon size={14} style={{ color }} />
          </div>
        </div>

        <div className="flex items-baseline gap-2">
          <div className="text-2xl font-bold font-mono" style={{ color }}>
            {animatedValue}
          </div>

          {sublabel && (
            <div className="text-[10px] text-text-dim truncate">
              {sublabel}
            </div>
          )}
        </div>
      </div>
    </button>
  );
}

function StatusRow({ icon: Icon, label, value, status }) {
  const color =
    status === "ok"
      ? "text-success"
      : status === "warn"
      ? "text-warning"
      : status === "error"
      ? "text-danger"
      : "text-text-muted";

  return (
    <div className="flex items-center justify-between py-2">
      <div className="flex items-center gap-2 text-xs text-text-muted">
        <Icon size={14} className="text-text-dim" />
        <span className="font-mono uppercase tracking-wide">{label}</span>
      </div>
      <div className={`text-xs font-mono font-semibold ${color}`}>{value}</div>
    </div>
  );
}

export default function Dashboard() {
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [events, setEvents] = useState([]);
  const [health, setHealth] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [timeRange, setTimeRange] = useState(24);
  const [topRules, setTopRules] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showTest, setShowTest] = useState(false);
  const [lastUpdated, setLastUpdated] = useState(null);

  const load = async (hoursOverride = null) => {
    const hours = hoursOverride ?? timeRange;
    setLoading(true);
    setError("");

    try {
      const [s, e, tl, rules] = await Promise.all([
        getStats(),
        getEvents({ limit: 8 }),
        getTimeline(hours),
        getTopRules(5),
      ]);

      setStats(s);
      setEvents(e);
      setTimeline(tl);
      setTopRules(rules);
      setLastUpdated(new Date());

      try {
        const h = await fetch("http://localhost:8000/health").then((r) =>
          r.json()
        );
        setHealth(h);
      } catch {
        setHealth({ status: "unreachable" });
      }
    } catch (err) {
      setError(err.message || "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  };

  const handleTimeRangeChange = (hours) => {
    setTimeRange(hours);
    load(hours);
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (loading && !stats) {
    return (
      <div className="flex items-center gap-2 text-text-muted text-sm">
        <RefreshCw size={14} className="animate-spin" />
        Loading dashboard…
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-danger text-sm bg-danger/10 border border-danger/30 rounded p-3 flex items-center gap-2">
        <AlertTriangle size={16} /> {error}
      </div>
    );
  }

  const actionData = ACTION_ORDER
    .map((k) => ({ name: k, value: stats.by_action?.[k] || 0 }))
    .filter((d) => d.value > 0);

  const riskData = RISK_ORDER
    .map((k) => ({ name: k, value: stats.by_risk_level?.[k] || 0 }))
    .filter((d) => d.value > 0);

  const visibleEvents = showTest
    ? events
    : events.filter(
        (e) => !String(e.client_id || "").startsWith("pytest-")
      );

  const highRiskCount = stats.by_risk_level?.high || 0;
  const blockedCount = stats.by_action?.block || 0;

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">Overview</h1>
          <p className="text-xs text-text-muted mt-1">
            AI traffic security monitoring ·{" "}
            {lastUpdated
              ? `Updated ${lastUpdated.toLocaleTimeString()}`
              : "loading…"}
          </p>
        </div>

        <button
          onClick={() => load()}
          className="text-xs font-mono px-3 py-2 rounded-md border border-border-subtle text-text-muted hover:text-accent hover:border-accent/40 transition-colors flex items-center gap-2"
        >
          <RefreshCw size={12} className={loading ? "animate-spin" : ""} />
          Refresh
        </button>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          label="Total Events"
          sublabel="All inspected AI requests"
          value={stats.total_events}
          icon={Activity}
          color="#24E6AC"
          to="/events"
        />

        <KpiCard
          label="Blocked"
          sublabel="High-risk policy blocks"
          value={blockedCount}
          icon={ShieldAlert}
          color="#FF6268"
          onClick={() => navigate("/events?action=block")}
        />

        <KpiCard
          label="High Risk"
          sublabel="Needs security attention"
          value={highRiskCount}
          icon={Zap}
          color="#F2B84B"
          onClick={() => navigate("/events?risk=high")}
        />

        <KpiCard
          label="Active Exceptions"
          sublabel="Scoped allowlists"
          value={stats.active_exceptions}
          icon={KeyRound}
          color="#38BDF8"
          to="/exceptions"
        />
      </div>

      {/* Review Status strip — compact */}
      <div className="bg-bg-surface border border-border-subtle rounded-lg px-4 py-2.5">
        <div className="flex items-center gap-6 flex-wrap">
          <div className="flex items-center gap-2">
            <AlertTriangle size={13} className="text-warning" />
            <span className="text-[10px] text-text-muted uppercase tracking-wider font-mono font-semibold">
              Review Status
            </span>
          </div>

          <Link
            to="/events"
            className="flex items-center gap-2 px-2 py-1 rounded hover:bg-bg-hover transition-colors"
          >
            <Clock size={12} className="text-warning" />
            <span className="text-xs font-mono text-warning font-bold">
              {stats.unreviewed || 0}
            </span>
            <span className="text-[11px] text-text-muted">Unreviewed</span>
          </Link>

          <div className="flex items-center gap-2 px-2 py-1">
            <XCircle size={12} className="text-danger" />
            <span className="text-xs font-mono text-danger font-bold">
              {stats.confirmed_threats || 0}
            </span>
            <span className="text-[11px] text-text-muted">
              Confirmed threats
            </span>
          </div>

          <div className="flex items-center gap-2 px-2 py-1">
            <CheckCircle2 size={12} className="text-success" />
            <span className="text-xs font-mono text-success font-bold">
              {stats.false_positives || 0}
            </span>
            <span className="text-[11px] text-text-muted">
              False positives
            </span>
          </div>
        </div>
      </div>

      {/* Activity Over Time chart */}
      <div className="bg-bg-surface border border-border-subtle rounded-lg p-4">
        <div className="flex items-center justify-between mb-3">
          <div>
            <div className="text-[11px] text-text-muted uppercase tracking-wider font-mono font-semibold mb-1">
              Activity Over Time
            </div>
            <div className="text-xs text-text-dim">
              AI requests and security events — last{" "}
              {timeRange === 1 ? "hour" : `${timeRange} hours`}
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            {[
              { label: "1h", hours: 1 },
              { label: "24h", hours: 24 },
              { label: "7d", hours: 168 },
              { label: "30d", hours: 720 },
            ].map((r) => (
              <button
                key={r.label}
                onClick={() => handleTimeRangeChange(r.hours)}
                className={`text-[11px] px-2.5 py-1 rounded font-mono transition-colors border ${
                  timeRange === r.hours
                    ? "border-accent text-accent bg-accent/10"
                    : "border-border-subtle text-text-muted hover:text-text-primary"
                }`}
              >
                {r.label}
              </button>
            ))}
          </div>
        </div>

        {timeline.length === 0 ? (
          <div className="h-40 flex items-center justify-center text-text-dim text-xs">
            No activity data yet
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={160}>
            <AreaChart
              data={timeline}
              margin={{ top: 5, right: 10, left: -10, bottom: 0 }}
            >
              <defs>
                <linearGradient id="colorTotal" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#24E6AC" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#24E6AC" stopOpacity={0} />
                </linearGradient>

                <linearGradient id="colorBlock" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#FF6268" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#FF6268" stopOpacity={0} />
                </linearGradient>
              </defs>

              <CartesianGrid
                strokeDasharray="3 3"
                stroke="#1D2A35"
                vertical={false}
              />

              <XAxis
                dataKey="hour"
                stroke="#8B98A5"
                fontSize={10}
                tickFormatter={(v) => {
                  const parts = v.split(" ");
                  return parts[1] || v;
                }}
              />

              <YAxis
                stroke="#8B98A5"
                fontSize={10}
                allowDecimals={false}
              />

              <Tooltip
                contentStyle={{
                  background: "#111B23",
                  border: "1px solid #1D2A35",
                  borderRadius: 6,
                  fontSize: 12,
                }}
                labelStyle={{ color: "#E6EDF3" }}
              />

              <Area
                type="monotone"
                dataKey="total"
                stroke="#24E6AC"
                strokeWidth={2}
                fill="url(#colorTotal)"
                name="Total"
              />

              <Area
                type="monotone"
                dataKey="block"
                stroke="#FF6268"
                strokeWidth={2}
                fill="url(#colorBlock)"
                name="Blocked"
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* Charts + Health — 3-col grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Events by Action — Donut */}
        <div className="bg-bg-surface border border-border-subtle rounded-lg p-4 lg:col-span-1">
          <div className="text-[11px] text-text-muted uppercase tracking-wider font-mono font-semibold mb-1">
            Events by Action
          </div>

          <div className="text-xs text-text-dim mb-3">
            Policy decisions across all traffic
          </div>

          {actionData.length === 0 ? (
            <div className="h-56 flex items-center justify-center text-text-dim text-xs">
              No events yet
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie
                  data={actionData}
                  dataKey="value"
                  nameKey="name"
                  sort={false}
                  cx="50%"
                  cy="50%"
                  innerRadius={48}
                  outerRadius={78}
                  paddingAngle={2}
                  stroke="#0B1118"
                  strokeWidth={2}
                >
                  {actionData.map((d) => (
                    <Cell key={d.name} fill={ACTION_COLORS[d.name]} />
                  ))}
                </Pie>

                <Tooltip
                  contentStyle={{
                    background: "#111B23",
                    border: "1px solid #1D2A35",
                    borderRadius: 6,
                    fontSize: 12,
                  }}
                  labelStyle={{ color: "#E6EDF3" }}
                  formatter={(value, name) => [
                    `${value} (${(
                      (value / actionData.reduce(
                        (a, b) => a + b.value,
                        0
                      )) *
                      100
                    ).toFixed(1)}%)`,
                    name,
                  ]}
                />

                <Legend
                  wrapperStyle={{ fontSize: 11, color: "#8B98A5" }}
                  iconType="circle"
                  iconSize={8}
                />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Risk Distribution — Donut */}
        <div className="bg-bg-surface border border-border-subtle rounded-lg p-4 lg:col-span-1">
          <div className="text-[11px] text-text-muted uppercase tracking-wider font-mono font-semibold mb-1">
            Risk Distribution
          </div>

          <div className="text-xs text-text-dim mb-3">
            Low → Medium → High
          </div>

          {riskData.length === 0 ? (
            <div className="h-56 flex items-center justify-center text-text-dim text-xs">
              No events yet
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie
                  data={riskData}
                  dataKey="value"
                  nameKey="name"
                  sort={false}
                  cx="50%"
                  cy="50%"
                  innerRadius={48}
                  outerRadius={78}
                  paddingAngle={2}
                  stroke="#0B1118"
                  strokeWidth={2}
                >
                  {riskData.map((d) => (
                    <Cell key={d.name} fill={RISK_COLORS[d.name]} />
                  ))}
                </Pie>

                <Tooltip
                  contentStyle={{
                    background: "#111B23",
                    border: "1px solid #1D2A35",
                    borderRadius: 6,
                    fontSize: 12,
                  }}
                  labelStyle={{ color: "#E6EDF3" }}
                  formatter={(value, name) => [
                    `${value} (${(
                      (value / riskData.reduce(
                        (a, b) => a + b.value,
                        0
                      )) *
                      100
                    ).toFixed(1)}%)`,
                    name,
                  ]}
                />

                <Legend
                  wrapperStyle={{ fontSize: 11, color: "#8B98A5" }}
                  iconType="circle"
                  iconSize={8}
                />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Gateway Health */}
        <div className="bg-bg-surface border border-border-subtle rounded-lg p-4 lg:col-span-1">
          <div className="text-[11px] text-text-muted uppercase tracking-wider font-mono font-semibold mb-1">
            Gateway Health
          </div>

          <div className="text-xs text-text-dim mb-3">
            Live status — separate from AI provider
          </div>

          <div className="space-y-0.5">
            <StatusRow
              icon={Server}
              label="API"
              value={health?.status === "ok" ? "● Online" : "● Offline"}
              status={health?.status === "ok" ? "ok" : "error"}
            />

            <StatusRow
              icon={Database}
              label="Database"
              value="● Connected"
              status="ok"
            />

            <StatusRow
              icon={Cpu}
              label="AI Provider"
              value={
                health?.environment === "development"
                  ? "mock / ollama"
                  : "unknown"
              }
              status="warn"
            />
          </div>

          <div className="border-t border-border-subtle mt-3 pt-3 text-[11px] text-text-dim font-mono">
            <div className="flex justify-between">
              <span>Service</span>
              <span className="text-text-muted">
                {health?.service || "—"}
              </span>
            </div>

            <div className="flex justify-between mt-1">
              <span>Version</span>
              <span className="text-text-muted">
                {health?.version || "—"}
              </span>
            </div>

            <div className="flex justify-between mt-1">
              <span>Env</span>
              <span className="text-text-muted">
                {health?.environment || "—"}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Top Triggered Rules */}
      <div className="bg-bg-surface border border-border-subtle rounded-lg p-4">
        <div className="flex items-center justify-between mb-3">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <TrendingUp size={14} className="text-accent" />
              <span className="text-[11px] text-text-muted uppercase tracking-wider font-mono font-semibold">
                Top Triggered Rules
              </span>
            </div>

            <div className="text-xs text-text-dim">
              Most frequent security rules — all events
            </div>
          </div>
        </div>

        {topRules.length === 0 ? (
          <div className="text-text-dim text-xs py-4">
            No rules triggered yet.
          </div>
        ) : (
          <div className="space-y-2">
            {topRules.map((r, i) => {
              const max = topRules[0]?.count || 1;
              const pct = (r.count / max) * 100;

              return (
                <div key={r.rule_id} className="flex items-center gap-3">
                  <div className="w-6 text-[10px] font-mono text-text-dim">
                    {String(i + 1).padStart(2, "0")}
                  </div>

                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-xs font-mono text-text-primary truncate">
                        {r.rule_id}
                      </span>

                      <span className="text-[11px] font-mono font-semibold text-accent ml-2 shrink-0">
                        {r.count}
                      </span>
                    </div>

                    <div className="h-1.5 bg-bg-elevated rounded-full overflow-hidden">
                      <div
                        className="h-full bg-accent/70 rounded-full transition-all duration-500"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Recent Events */}
      <div className="bg-bg-surface border border-border-subtle rounded-lg overflow-hidden">
        <div className="flex items-center justify-between p-4 border-b border-border-subtle">
          <div>
            <div className="text-[11px] text-text-muted uppercase tracking-wider font-mono font-semibold">
              Recent Events
            </div>

            <div className="text-xs text-text-dim mt-0.5">
              Latest {visibleEvents.length} inspected requests
            </div>
          </div>

          <div className="flex items-center gap-3">
            <label className="flex items-center gap-2 text-xs text-text-muted cursor-pointer">
              <input
                type="checkbox"
                checked={showTest}
                onChange={(e) => setShowTest(e.target.checked)}
                className="accent-accent"
              />
              Show test traffic
            </label>

            <Link
              to="/events"
              className="text-xs text-accent hover:text-accent-hover font-mono flex items-center gap-1 transition-colors"
            >
              View all <ArrowRight size={12} />
            </Link>
          </div>
        </div>

        {visibleEvents.length === 0 ? (
          <div className="p-8 text-center text-text-dim text-sm">
            <Activity size={24} className="mx-auto mb-2 opacity-30" />
            No events to show. Send requests to /api/chat to generate events.
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-[11px] text-text-muted uppercase font-mono border-b border-border-subtle">
                <th className="text-left py-2.5 px-4 font-semibold">Time</th>
                <th className="text-left py-2.5 px-4 font-semibold">
                  Client
                </th>
                <th className="text-left py-2.5 px-4 font-semibold">
                  Action
                </th>
                <th className="text-left py-2.5 px-4 font-semibold">
                  Risk
                </th>
                <th className="text-left py-2.5 px-4 font-semibold">
                  Rule
                </th>
              </tr>
            </thead>

            <tbody>
              {visibleEvents.map((e) => (
                <tr
                  key={e.id}
                  onClick={() => navigate("/events")}
                  className="border-b border-border-subtle/50 hover:bg-bg-hover cursor-pointer transition-colors"
                >
                  <td className="py-2.5 px-4 font-mono text-xs text-text-muted">
                    {new Date(e.timestamp).toLocaleTimeString()}
                  </td>

                  <td className="py-2.5 px-4 font-mono text-xs text-text-primary">
                    {e.client_id || "—"}
                  </td>

                  <td className="py-2.5 px-4">
                    <span
                      className={`text-[11px] px-2 py-0.5 border rounded font-mono ${
                        ACTION_BADGE[e.action] ||
                        "bg-bg-elevated text-text-muted"
                      }`}
                    >
                      {e.action}
                    </span>
                  </td>

                  <td
                    className={`py-2.5 px-4 text-xs font-mono font-semibold ${
                      RISK_BADGE[e.risk_level] || "text-text-muted"
                    }`}
                  >
                    {e.risk_level}
                  </td>

                  <td className="py-2.5 px-4 font-mono text-xs text-text-muted truncate max-w-[260px]">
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
