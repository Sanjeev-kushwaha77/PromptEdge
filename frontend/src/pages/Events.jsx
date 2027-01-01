
import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Search,
  Filter,
  RefreshCw,
  X,
  ShieldAlert,
  AlertTriangle,
  Download,
  Info,
} from "lucide-react";
import { getEvents } from "../api";
import EventModal from "../components/EventModal";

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

const ACTIONS = ["allow", "block", "tokenize", "redact", "alert"];
const RISKS = ["low", "medium", "high"];

export default function Events() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState(null);
  const [search, setSearch] = useState("");
  const [showTest, setShowTest] = useState(false);

  // Filter state comes from URL params
  const actionFilter = searchParams.get("action") || "";
  const riskFilter = searchParams.get("risk") || "";

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      // Server-side action filter (backend supports action_filter)
      const rows = await getEvents({
        limit: 200,
        action: actionFilter || null,
      });
      setEvents(rows);
    } catch (err) {
      setError(err.message || "Failed to load events");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [actionFilter]);

  // Client-side risk filter + search + test traffic filter
  const filtered = useMemo(() => {
    let out = events;

    if (riskFilter) {
      out = out.filter((e) => e.risk_level === riskFilter);
    }

    if (!showTest) {
      out = out.filter((e) => !String(e.client_id || "").startsWith("pytest-"));
    }

    if (search.trim()) {
      const q = search.trim().toLowerCase();
      out = out.filter((e) => {
        const hay = [
          e.client_id,
          e.request_id,
          e.reason,
          e.rules_applied,
          e.action,
          e.risk_level,
        ]
          .filter(Boolean)
          .join(" ")
          .toLowerCase();
        return hay.includes(q);
      });
    }

    return out;
  }, [events, riskFilter, search, showTest]);

  const setFilter = (key, value) => {
    const next = new URLSearchParams(searchParams);
    if (value) next.set(key, value);
    else next.delete(key);
    setSearchParams(next, { replace: true });
  };

  const clearFilters = () => {
    setSearchParams(new URLSearchParams(), { replace: true });
    setSearch("");
  };
    const exportCsv = () => {
    if (filtered.length === 0) return;

    const headers = [
      "id",
      "timestamp",
      "client_id",
      "action",
      "risk_level",
      "risk_score",
      "reason",
      "rules_applied",
      "findings_count",
      "alert_emitted",
      "model",
      "latency_ms",
      "analyst_verdict",
      "analyst_note",
      "request_id",
    ];

    const escape = (v) => {
      if (v === null || v === undefined) return "";
      const s = String(v);
      if (s.includes(",") || s.includes('"') || s.includes("\n")) {
        return `"${s.replace(/"/g, '""')}"`;
      }
      return s;
    };

    const rows = filtered.map((e) =>
      [
        e.id,
        e.timestamp,
        e.client_id,
        e.action,
        e.risk_level,
        e.risk_score,
        e.reason,
        e.rules_applied,
        e.findings_count,
        e.alert_emitted,
        e.model,
        e.latency_ms,
        e.analyst_verdict,
        e.analyst_note,
        e.request_id,
      ]
        .map(escape)
        .join(",")
    );

    const csv = [headers.join(","), ...rows].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    const now = new Date();
    const stamp = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}_${String(now.getHours()).padStart(2, "0")}${String(now.getMinutes()).padStart(2, "0")}`;

    link.href = url;
    link.download = `promptedge_events_${stamp}.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const hasFilters = actionFilter || riskFilter || search.trim();

  return (
    <div className="space-y-5">
      {/* Header */}
            <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">
            Security Events
          </h1>
          <p className="text-xs text-text-muted mt-1">
            {filtered.length} of {events.length} events shown
            {hasFilters && " · filters active"}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={exportCsv}
            disabled={filtered.length === 0}
            className="text-xs font-mono px-3 py-2 rounded-md border border-border-subtle text-text-muted hover:text-accent hover:border-accent/40 transition-colors flex items-center gap-2 disabled:opacity-40 disabled:cursor-not-allowed"
            title={filtered.length === 0 ? "No events to export" : "Export filtered events as CSV"}
          >
            <Download size={12} />
            Export CSV
          </button>
          <button
            onClick={load}
            className="text-xs font-mono px-3 py-2 rounded-md border border-border-subtle text-text-muted hover:text-accent hover:border-accent/40 transition-colors flex items-center gap-2"
          >
            <RefreshCw size={12} className={loading ? "animate-spin" : ""} />
            Refresh
          </button>
        </div>
      </div>

      {/* Search + filters toolbar */}
      <div className="bg-bg-surface border border-border-subtle rounded-lg p-4 space-y-3">
        {/* Search bar */}
        <div className="relative">
          <Search
            size={14}
            className="absolute left-3 top-1/2 -translate-y-1/2 text-text-dim"
          />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by client, request ID, reason, or rule…"
            className="w-full bg-bg-elevated border border-border-subtle rounded-md pl-9 pr-3 py-2 text-text-primary text-sm placeholder:text-text-dim focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/30 transition-all"
          />
        </div>

        {/* Filter chips */}
        <div className="flex flex-wrap items-center gap-4">
          {/* Action filters */}
          <div className="flex items-center gap-1.5">
            <Filter size={12} className="text-text-dim" />
            <span className="text-[10px] text-text-dim font-mono uppercase tracking-wider mr-1">
              Action
            </span>
            <Chip
              active={!actionFilter}
              onClick={() => setFilter("action", "")}
            >
              all
            </Chip>
            {ACTIONS.map((a) => (
              <Chip
                key={a}
                active={actionFilter === a}
                onClick={() => setFilter("action", a)}
              >
                {a}
              </Chip>
            ))}
          </div>

          {/* Risk filters */}
          <div className="flex items-center gap-1.5">
            <AlertTriangle size={12} className="text-text-dim" />
            <span className="text-[10px] text-text-dim font-mono uppercase tracking-wider mr-1">
              Risk
            </span>
            <Chip active={!riskFilter} onClick={() => setFilter("risk", "")}>
              all
            </Chip>
            {RISKS.map((r) => (
              <Chip
                key={r}
                active={riskFilter === r}
                onClick={() => setFilter("risk", r)}
              >
                {r}
              </Chip>
            ))}
          </div>

          {/* Test traffic toggle */}
          <label className="flex items-center gap-2 text-xs text-text-muted cursor-pointer ml-auto">
            <input
              type="checkbox"
              checked={showTest}
              onChange={(e) => setShowTest(e.target.checked)}
              className="accent-accent"
            />
            Show test traffic
          </label>

          {/* Clear button */}
          {hasFilters && (
            <button
              onClick={clearFilters}
              className="text-xs text-text-muted hover:text-danger transition-colors flex items-center gap-1"
            >
              <X size={12} /> Clear
            </button>
          )}
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="text-danger text-sm bg-danger/10 border border-danger/30 rounded-lg p-3 flex items-center gap-2">
          <AlertTriangle size={16} /> {error}
        </div>
      )}

      {/* Table */}
      {loading ? (
        <div className="flex items-center gap-2 text-text-muted text-sm">
          <RefreshCw size={14} className="animate-spin" />
          Loading events…
        </div>
      ) : filtered.length === 0 ? (
        <div className="bg-bg-surface border border-border-subtle rounded-lg p-10 text-center">
          <ShieldAlert size={32} className="mx-auto mb-3 text-text-dim opacity-40" />
          <div className="text-text-primary font-semibold mb-1">
            {events.length === 0
              ? "No events yet"
              : "No events match your filters"}
          </div>
          <div className="text-xs text-text-muted">
            {events.length === 0
              ? "Send requests to /api/chat to generate audit events."
              : "Try clearing filters or adjusting your search."}
          </div>
          {hasFilters && (
            <button
              onClick={clearFilters}
              className="mt-4 text-xs px-3 py-1.5 rounded border border-accent/40 text-accent hover:bg-accent/10 font-mono"
            >
              Clear filters
            </button>
          )}
        </div>
      ) : (
        <div className="bg-bg-surface border border-border-subtle rounded-lg overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-[11px] text-text-muted uppercase font-mono border-b border-border-subtle">
                <th className="text-left py-2.5 px-3 font-semibold">#</th>
                <th className="text-left py-2.5 px-3 font-semibold">Time</th>
                <th className="text-left py-2.5 px-3 font-semibold">Client</th>
                <th className="text-left py-2.5 px-3 font-semibold">Action</th>
                <th className="text-left py-2.5 px-3 font-semibold">Risk</th>
                <th className="text-left py-2.5 px-3 font-semibold">Rule</th>
                <th className="text-left py-2.5 px-3 font-semibold">Verdict</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((e) => (
                <tr
                  key={e.id}
                  onClick={() => setSelected(e)}
                  className="border-b border-border-subtle/50 hover:bg-bg-hover cursor-pointer transition-colors"
                >
                  <td className="py-2.5 px-3 font-mono text-xs text-text-dim">
                    {e.id}
                  </td>
                  <td className="py-2.5 px-3 font-mono text-xs text-text-muted">
                    {new Date(e.timestamp).toLocaleTimeString()}
                  </td>
                  <td className="py-2.5 px-3 font-mono text-xs text-text-primary">
                    {e.client_id || "—"}
                  </td>
                  <td className="py-2.5 px-3">
                    <span
                      className={`text-[11px] px-2 py-0.5 border rounded font-mono ${
                        ACTION_BADGE[e.action] || "bg-bg-elevated text-text-muted"
                      }`}
                    >
                      {e.action}
                    </span>
                  </td>
                  <td
                    className={`py-2.5 px-3 text-xs font-mono font-semibold ${
                      RISK_BADGE[e.risk_level] || "text-text-muted"
                    }`}
                  >
                    {e.risk_level}
                  </td>
                  <td className="py-2.5 px-3 font-mono text-xs text-text-muted truncate max-w-[240px]">
                    {e.rules_applied || "—"}
                  </td>
                  <td className="py-2.5 px-3 text-xs font-mono">
                    {e.analyst_verdict === "confirmed_threat" && (
                      <span className="text-danger">✓ threat</span>
                    )}
                    {e.analyst_verdict === "false_positive" && (
                      <span className="text-success">✗ FP</span>
                    )}
                    {e.analyst_verdict === "inconclusive" && (
                      <span className="text-warning">⚠ inconcl.</span>
                    )}
                    {!e.analyst_verdict && (
                      <span className="text-text-dim">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {selected && (
        <EventModal
          event={selected}
          onClose={() => setSelected(null)}
          onUpdated={() => load()}
        />
      )}
    </div>
  );
}

function Chip({ active, onClick, children }) {
  return (
    <button
      onClick={onClick}
      className={`text-[11px] px-2.5 py-1 rounded font-mono transition-colors border ${
        active
          ? "border-accent text-accent bg-accent/10"
          : "border-border-subtle text-text-muted hover:text-text-primary hover:border-border-strong"
      }`}
    >
      {children}
    </button>
  );
}
