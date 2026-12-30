import { useEffect, useState } from "react";
import { getEvents } from "../api";
import EventModal from "../components/EventModal";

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

export default function Events() {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionFilter, setActionFilter] = useState("");
  const [selected, setSelected] = useState(null);

  const load = async (action = actionFilter) => {
    setLoading(true);
    setError("");
    try {
      const rows = await getEvents({ limit: 100, action: action || null });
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

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-semibold">Events</h1>
        <button
          onClick={() => load()}
          className="text-xs font-mono px-3 py-2 border border-border-subtle rounded text-text-muted hover:text-accent-green hover:border-accent-green/30 transition-colors"
        >
          ⟳ Refresh
        </button>
      </div>

      {/* Filter */}
      <div className="mb-4 flex items-center gap-2">
        <span className="text-xs text-text-muted font-mono uppercase">Filter:</span>
        {["", "allow", "block", "tokenize", "redact", "alert"].map((a) => (
          <button
            key={a}
            onClick={() => setActionFilter(a)}
            className={`text-xs px-3 py-1 rounded border font-mono transition-colors ${
              actionFilter === a
                ? "border-accent-green text-accent-green bg-accent-green/10"
                : "border-border-subtle text-text-muted hover:text-text-primary"
            }`}
          >
            {a || "all"}
          </button>
        ))}
      </div>

      {error && (
        <div className="text-danger text-sm bg-danger/10 border border-danger/30 rounded p-3 mb-4">
          ⚠ {error}
        </div>
      )}

      {loading ? (
        <div className="text-text-muted text-sm">Loading…</div>
      ) : events.length === 0 ? (
        <div className="text-text-muted text-sm bg-bg-card border border-border-subtle rounded p-6">
          No events yet. Trigger /api/chat to generate events.
        </div>
      ) : (
        <div className="bg-bg-card border border-border-subtle rounded overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-xs text-text-muted uppercase font-mono border-b border-border-subtle">
                <th className="text-left py-2 px-3">#</th>
                <th className="text-left py-2 px-3">Time</th>
                <th className="text-left py-2 px-3">Client</th>
                <th className="text-left py-2 px-3">Action</th>
                <th className="text-left py-2 px-3">Risk</th>
                <th className="text-left py-2 px-3">Rules</th>
                <th className="text-left py-2 px-3">Verdict</th>
              </tr>
            </thead>
            <tbody>
              {events.map((e) => (
                <tr
                  key={e.id}
                  onClick={() => setSelected(e)}
                  className="border-b border-border-subtle/50 hover:bg-bg-elevated cursor-pointer"
                >
                  <td className="py-2 px-3 font-mono text-xs text-text-muted">
                    {e.id}
                  </td>
                  <td className="py-2 px-3 font-mono text-xs">
                    {new Date(e.timestamp).toLocaleTimeString()}
                  </td>
                  <td className="py-2 px-3 font-mono text-xs">
                    {e.client_id || "—"}
                  </td>
                  <td className="py-2 px-3">
                    <span
                      className={`text-xs px-2 py-0.5 border rounded font-mono ${
                        ACTION_BADGE[e.action] || "bg-bg-elevated"
                      }`}
                    >
                      {e.action}
                    </span>
                  </td>
                  <td className={`py-2 px-3 text-xs font-mono font-semibold ${RISK_BADGE[e.risk_level] || ""}`}>
                    {e.risk_level}
                  </td>
                  <td className="py-2 px-3 font-mono text-xs text-text-muted truncate max-w-[240px]">
                    {e.rules_applied || "—"}
                  </td>
                  <td className="py-2 px-3 text-xs font-mono">
                    {e.analyst_verdict === "confirmed_threat" && (
                      <span className="text-danger">✓ threat</span>
                    )}
                    {e.analyst_verdict === "false_positive" && (
                      <span className="text-success">✗ FP</span>
                    )}
                    {!e.analyst_verdict && (
                      <span className="text-text-muted">—</span>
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