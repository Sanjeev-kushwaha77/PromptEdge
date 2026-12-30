import { useState } from "react";
import { setVerdict } from "../api";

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

const VERDICT_LABEL = {
  confirmed_threat: "✓ Confirmed Threat",
  false_positive: "✗ False Positive",
};

export default function EventModal({ event, onClose, onUpdated }) {
  const [verdict, setVerdict] = useState(event.analyst_verdict || "");
  const [note, setNote] = useState(event.analyst_note || "");
  const [createException, setCreateException] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);

  const handleSave = async (newVerdict) => {
    setSaving(true);
    setError("");
    setSaved(false);
    try {
      await setVerdict(
        event.id,
        newVerdict,
        note || null,
        newVerdict === "false_positive" ? createException : false,
        7
      );
      setVerdict(newVerdict);
      setSaved(true);
      if (onUpdated) onUpdated();
    } catch (err) {
      setError(err.message || "Failed to save verdict");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="bg-bg-card border border-border-subtle rounded-md w-full max-w-2xl max-h-[90vh] overflow-auto shadow-glow-green-strong"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-border-subtle">
          <div className="font-mono text-accent-green text-sm">
            EVENT #{event.id}
          </div>
          <button
            onClick={onClose}
            className="text-text-muted hover:text-text-primary text-xl leading-none"
          >
            ×
          </button>
        </div>

        {/* Body — the "Request Inspector" */}
        <div className="p-4 space-y-4 font-mono text-sm">
          <Row label="Request ID" value={event.request_id || "—"} mono />
          <Row
            label="Time"
            value={new Date(event.timestamp).toLocaleString()}
            mono
          />
          <Row label="Client" value={event.client_id || "—"} mono />

          <div className="border-t border-border-subtle my-3" />

          {/* Decision section */}
          <div className="text-xs text-text-muted uppercase mb-2">
            Decision
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Action">
              <span
                className={`text-xs px-2 py-0.5 border rounded ${
                  ACTION_BADGE[event.action] || "bg-bg-elevated text-text-muted"
                }`}
              >
                {event.action}
              </span>
            </Field>
            <Field label="Risk">
              <span className={`font-semibold ${RISK_BADGE[event.risk_level] || ""}`}>
                {event.risk_level} ({event.risk_score.toFixed(2)})
              </span>
            </Field>
            <Field label="Reason">
              <span className="text-text-primary">{event.reason}</span>
            </Field>
            <Field label="Findings">
              <span className="text-text-primary">{event.findings_count}</span>
            </Field>
            <Field label="Model">
              <span className="text-text-primary">{event.model || "—"}</span>
            </Field>
            <Field label="Latency">
              <span className="text-text-primary">
                {event.latency_ms != null ? `${event.latency_ms.toFixed(1)} ms` : "—"}
              </span>
            </Field>
          </div>

          <Field label="Rules Applied">
            {event.rules_applied ? (
              <div className="flex flex-wrap gap-1 mt-1">
                {event.rules_applied.split(",").map((r, i) => (
                  <span
                    key={i}
                    className="text-xs px-2 py-0.5 border border-accent-green/30 bg-accent-green/10 text-accent-green rounded font-mono"
                  >
                    {r}
                  </span>
                ))}
              </div>
            ) : (
              <span className="text-text-muted">—</span>
            )}
          </Field>

          <div className="border-t border-border-subtle my-3" />

          {/* Analyst verdict */}
          <div className="text-xs text-text-muted uppercase mb-2">
            Analyst Verdict
          </div>

          {event.analyst_verdict && (
            <div className="bg-accent-cyan/10 border border-accent-cyan/30 rounded p-2 text-xs">
              Current: <span className="text-accent-cyan font-semibold">{VERDICT_LABEL[event.analyst_verdict] || event.analyst_verdict}</span>
              {event.analyst_note && (
                <div className="text-text-muted mt-1">Note: {event.analyst_note}</div>
              )}
            </div>
          )}

          <div>
            <label className="block text-xs text-text-muted mb-1">
              Note (optional)
            </label>
            <textarea
              value={note}
              onChange={(e) => setNote(e.target.value)}
              rows={2}
              placeholder="Why is this event true/false positive?"
              className="w-full bg-bg-elevated border border-border-subtle rounded px-3 py-2 text-text-primary text-sm font-sans focus:outline-none focus:border-accent-green"
            />
          </div>

          <label className="flex items-center gap-2 text-xs text-text-muted">
            <input
              type="checkbox"
              checked={createException}
              onChange={(e) => setCreateException(e.target.checked)}
              className="accent-accent-green"
            />
            Create 7-day scoped exception for this client + rule (only on false positive)
          </label>

          {error && (
            <div className="text-danger text-xs bg-danger/10 border border-danger/30 rounded p-2">
              ⚠ {error}
            </div>
          )}
          {saved && (
            <div className="text-success text-xs bg-success/10 border border-success/30 rounded p-2">
              ✓ Verdict saved
            </div>
          )}

          <div className="flex gap-3 pt-2">
            <button
              onClick={() => handleSave("confirmed_threat")}
              disabled={saving}
              className="flex-1 bg-danger/20 text-danger border border-danger/40 hover:bg-danger/30 rounded py-2 text-sm font-semibold transition-colors disabled:opacity-50"
            >
              ✓ Confirmed Threat
            </button>
            <button
              onClick={() => handleSave("false_positive")}
              disabled={saving}
              className="flex-1 bg-success/20 text-success border border-success/40 hover:bg-success/30 rounded py-2 text-sm font-semibold transition-colors disabled:opacity-50"
            >
              ✗ False Positive
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

function Row({ label, value }) {
  return (
    <div className="flex gap-2">
      <span className="text-text-muted w-32 shrink-0 text-xs uppercase">{label}</span>
      <span className="text-text-primary text-xs break-all">{value}</span>
    </div>
  );
}

function Field({ label, children }) {
  return (
    <div>
      <div className="text-xs text-text-muted uppercase mb-1">{label}</div>
      <div className="text-sm">{children}</div>
    </div>
  );
}