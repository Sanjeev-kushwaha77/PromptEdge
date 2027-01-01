import { useEffect, useState } from "react";
import {
  X,
  ShieldAlert,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  HelpCircle,
  Lock,
  ChevronRight,
  Copy,
  Check,
} from "lucide-react";
import { setVerdict, getEventEvidence } from "../api";
import { useToast } from "./Toast";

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

const VERDICT_LABEL = {
  confirmed_threat: "✓ Confirmed Threat",
  false_positive: "✗ False Positive",
  inconclusive: "⚠ Inconclusive",
};

export default function EventModal({ event, onClose, onUpdated }) {
  const toast = useToast();
  const [note, setNote] = useState(event.analyst_note || "");
  const [createException, setCreateException] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [evidence, setEvidence] = useState([]);
  const [evidenceLoading, setEvidenceLoading] = useState(true);
  const [copiedId, setCopiedId] = useState(false);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const rows = await getEventEvidence(event.id);
        if (active) setEvidence(rows);
      } catch {
        if (active) setEvidence([]);
      } finally {
        if (active) setEvidenceLoading(false);
      }
    })();
    return () => { active = false; };
  }, [event.id]);

  const handleSave = async (newVerdict) => {
    setSaving(true);
    setError("");
    try {
      await setVerdict(
        event.id,
        newVerdict,
        note || null,
        newVerdict === "false_positive" ? createException : false,
        7
      );
      toast(`Verdict saved: ${VERDICT_LABEL[newVerdict]}`, "success");
      if (onUpdated) onUpdated();
      onClose();
    } catch (err) {
      setError(err.message || "Failed to save verdict");
    } finally {
      setSaving(false);
    }
  };

  const handleCopyId = async () => {
    try {
      await navigator.clipboard.writeText(event.request_id || `#${event.id}`);
      setCopiedId(true);
      setTimeout(() => setCopiedId(false), 1500);
    } catch {}
  };

  // Pipeline stages — infer from action + reason
  const pipelineStages = [
    { label: "Prompt received", status: "complete" },
    {
      label: "Security inspection",
      status:
        event.action === "block"
          ? "blocked"
          : event.action === "tokenize" || event.action === "redact"
          ? "processed"
          : "passed",
    },
    {
      label: "Provider forwarding",
      status:
        event.action === "block" && event.reason !== "response_leak_detected"
          ? "skipped"
          : event.reason === "response_leak_detected"
          ? "complete"
          : "complete",
    },
    {
      label: "Response inspection",
      status:
        event.action === "block" && event.reason !== "response_leak_detected"
          ? "not_reached"
          : event.reason === "response_leak_detected"
          ? "blocked"
          : "passed",
    },
  ];

  return (
        <div
      className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4 animate-fade-in"
      onClick={onClose}
    >
      <div
        className="bg-bg-surface border border-border-subtle rounded-lg w-full max-w-3xl max-h-[90vh] overflow-auto shadow-card animate-modal-in"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-border-subtle sticky top-0 bg-bg-surface z-10">
          <div className="flex items-center gap-3">
            <div className="font-mono text-accent text-sm font-semibold">
              EVENT #{event.id}
            </div>
            <span
              className={`text-[11px] px-2 py-0.5 border rounded font-mono ${
                ACTION_BADGE[event.action] || "bg-bg-elevated"
              }`}
            >
              {event.action.toUpperCase()}
            </span>
            <span
              className={`text-[11px] font-mono font-semibold ${
                RISK_BADGE[event.risk_level] || ""
              }`}
            >
              {event.risk_level.toUpperCase()} · {event.risk_score.toFixed(2)}
            </span>
          </div>
          <button
            onClick={onClose}
            className="text-text-muted hover:text-text-primary transition-colors"
          >
            <X size={18} />
          </button>
        </div>

        <div className="p-5 space-y-6">
          {/* 01 — Detection Summary */}
          <Section number="01" title="Detection Summary">
            <div className="grid grid-cols-2 gap-x-6 gap-y-3 text-sm">
              <Field label="Request ID">
                <button
                  onClick={handleCopyId}
                  className="font-mono text-xs text-accent-cyan hover:text-accent flex items-center gap-1.5 transition-colors"
                >
                  <span className="truncate max-w-[260px]">
                    {event.request_id || "—"}
                  </span>
                  {copiedId ? <Check size={11} /> : <Copy size={11} />}
                </button>
              </Field>
              <Field label="Time">
                <span className="font-mono text-xs">
                  {new Date(event.timestamp).toLocaleString()}
                </span>
              </Field>
              <Field label="Client">
                <span className="font-mono text-xs text-accent-cyan">
                  {event.client_id || "—"}
                </span>
              </Field>
              <Field label="Model">
                <span className="font-mono text-xs">
                  {event.model || "—"}
                </span>
              </Field>
              <Field label="Reason">
                <span className="font-mono text-xs">{event.reason}</span>
              </Field>
              <Field label="Findings">
                <span className="font-mono text-xs">{event.findings_count}</span>
              </Field>
              <Field label="Latency">
                <span className="font-mono text-xs">
                  {event.latency_ms != null
                    ? `${event.latency_ms.toFixed(1)} ms`
                    : "—"}
                </span>
              </Field>
              <Field label="Alert">
                <span className="font-mono text-xs">
                  {event.alert_emitted ? "Yes — awaiting review" : "No"}
                </span>
              </Field>
            </div>

            <div className="mt-4 pt-4 border-t border-border-subtle">
              <div className="text-[11px] text-text-muted uppercase tracking-wider font-mono font-semibold mb-2">
                Rules Applied
              </div>
              {event.rules_applied ? (
                <div className="flex flex-wrap gap-1.5">
                  {event.rules_applied.split(",").map((r, i) => (
                    <span
                      key={i}
                      className="text-[11px] px-2 py-0.5 border border-accent/30 bg-accent/10 text-accent rounded font-mono"
                    >
                      {r.trim()}
                    </span>
                  ))}
                </div>
              ) : (
                <span className="text-text-dim text-xs">None</span>
              )}
            </div>
          </Section>

          {/* 02 — Evidence */}
          <Section
            number="02"
            title={`Evidence${evidence.length > 0 ? ` (${evidence.length})` : ""}`}
          >
            {evidenceLoading ? (
              <div className="text-text-muted text-xs font-mono">
                Loading evidence…
              </div>
            ) : evidence.length === 0 ? (
              <div className="text-text-dim text-xs font-mono bg-bg-elevated border border-border-subtle rounded p-3">
                No sanitized evidence captured for this event.
              </div>
            ) : (
              <div className="space-y-3">
                {evidence.map((ev, i) => (
                  <div
                    key={ev.id}
                    className="bg-bg-elevated border border-border-subtle rounded-md overflow-hidden"
                  >
                    <div className="px-3 py-2 border-b border-border-subtle flex items-center justify-between">
                      <div className="text-[11px] font-mono text-text-muted uppercase tracking-wider">
                        Finding #{i + 1}
                      </div>
                      <div className="text-[11px] font-mono text-text-dim">
                        {ev.inspection_stage === "incoming_prompt"
                          ? "Incoming prompt"
                          : "AI response"}
                      </div>
                    </div>
                    <div className="p-3 space-y-2">
                      <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 text-xs">
                        <MetaRow label="Detector" value={ev.detector} />
                        <MetaRow label="Category" value={ev.category} />
                        <MetaRow label="Rule" value={ev.rule_id} highlight />
                        <MetaRow
                          label="Position"
                          value={
                            ev.start_offset != null && ev.end_offset != null
                              ? `${ev.start_offset}–${ev.end_offset}`
                              : "—"
                          }
                        />
                      </div>
                      <div className="bg-bg-primary border border-border-subtle rounded px-3 py-2 mt-2">
                        <div className="text-[10px] text-text-muted font-mono uppercase tracking-wider mb-1">
                          Masked context snippet
                        </div>
                        <div className="font-mono text-xs text-accent break-all">
                          {"> "}
                          {ev.masked_snippet}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Section>

          {/* 03 — Inspection Pipeline */}
          <Section number="03" title="Inspection Pipeline">
            <div className="bg-bg-elevated border border-border-subtle rounded-md divide-y divide-border-subtle">
              {pipelineStages.map((stage, i) => (
                <div
                  key={stage.label}
                  className="px-3 py-2.5 flex items-center justify-between"
                >
                  <div className="flex items-center gap-3 text-sm">
                    <div className="w-6 h-6 rounded-full bg-bg-primary border border-border-subtle flex items-center justify-center text-[10px] font-mono text-text-muted">
                      {i + 1}
                    </div>
                    <span className="text-text-primary">{stage.label}</span>
                  </div>
                  <StageStatus status={stage.status} />
                </div>
              ))}
            </div>
          </Section>

          {/* 04 — Privacy Notice */}
          <Section number="04" title="Privacy Notice">
            <div className="bg-accent/5 border border-accent/20 rounded-md p-3 flex gap-3">
              <Lock size={16} className="text-accent shrink-0 mt-0.5" />
              <div className="text-xs text-text-muted leading-relaxed">
                <span className="text-accent font-semibold">
                  Privacy-preserving evidence.
                </span>{" "}
                The full original prompt and AI response are{" "}
                <span className="text-text-primary font-semibold">not retained</span>.
                Only sanitized snippets (masked values with limited context)
                are stored for analyst investigation.
              </div>
            </div>
          </Section>

          {/* 05 — Analyst Verdict */}
          <Section number="05" title="Analyst Verdict">
            {event.analyst_verdict && (
              <div className="bg-accent-cyan/10 border border-accent-cyan/30 rounded-md p-3 text-xs mb-3">
                <span className="text-text-muted">Current verdict: </span>
                <span className="text-accent-cyan font-mono font-semibold">
                  {VERDICT_LABEL[event.analyst_verdict] || event.analyst_verdict}
                </span>
                {event.analyst_note && (
                  <div className="text-text-muted mt-1">
                    Note: {event.analyst_note}
                  </div>
                )}
              </div>
            )}

            <div>
              <label className="block text-[11px] text-text-muted mb-1.5 font-mono uppercase tracking-wider">
                Investigation note
              </label>
              <textarea
                value={note}
                onChange={(e) => setNote(e.target.value)}
                rows={2}
                placeholder="Record why this detection is genuine, false positive, or inconclusive…"
                className="w-full bg-bg-elevated border border-border-subtle rounded-md px-3 py-2 text-text-primary text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/30 transition-all"
              />
            </div>

            <label className="flex items-center gap-2 text-xs text-text-muted mt-3 cursor-pointer">
              <input
                type="checkbox"
                checked={createException}
                onChange={(e) => setCreateException(e.target.checked)}
                className="accent-accent"
              />
              Create 7-day scoped exception for this client + rule (only on false positive)
            </label>

            {error && (
              <div className="mt-3 text-danger text-xs bg-danger/10 border border-danger/30 rounded-md p-2.5">
                ⚠ {error}
              </div>
            )}

            <div className="grid grid-cols-3 gap-2 mt-4">
              <button
                onClick={() => handleSave("confirmed_threat")}
                disabled={saving}
                className="bg-danger/15 text-danger border border-danger/40 hover:bg-danger/25 rounded-md py-2.5 text-xs font-semibold transition-colors disabled:opacity-50 flex items-center justify-center gap-1.5"
              >
                <CheckCircle2 size={13} /> Confirmed Threat
              </button>
              <button
                onClick={() => handleSave("false_positive")}
                disabled={saving}
                className="bg-success/15 text-success border border-success/40 hover:bg-success/25 rounded-md py-2.5 text-xs font-semibold transition-colors disabled:opacity-50 flex items-center justify-center gap-1.5"
              >
                <XCircle size={13} /> False Positive
              </button>
              <button
                onClick={() => handleSave("inconclusive")}
                disabled={saving}
                className="bg-warning/15 text-warning border border-warning/40 hover:bg-warning/25 rounded-md py-2.5 text-xs font-semibold transition-colors disabled:opacity-50 flex items-center justify-center gap-1.5"
              >
                <HelpCircle size={13} /> Inconclusive
              </button>
            </div>
          </Section>
        </div>
      </div>
    </div>
  );
}

function Section({ number, title, children }) {
  return (
    <div>
      <div className="flex items-center gap-2 mb-3">
        <span className="text-[10px] font-mono text-accent tracking-widest">
          {number}
        </span>
        <span className="text-text-dim text-[10px]">—</span>
        <span className="text-[11px] text-text-muted uppercase tracking-wider font-mono font-semibold">
          {title}
        </span>
      </div>
      {children}
    </div>
  );
}

function Field({ label, children }) {
  return (
    <div>
      <div className="text-[10px] text-text-muted uppercase tracking-wider font-mono mb-1">
        {label}
      </div>
      <div className="text-text-primary">{children}</div>
    </div>
  );
}

function MetaRow({ label, value, highlight }) {
  return (
    <div className="flex gap-2">
      <span className="text-text-muted font-mono w-20 shrink-0 uppercase text-[10px]">
        {label}
      </span>
      <span
        className={`font-mono text-xs break-all ${
          highlight ? "text-accent" : "text-text-primary"
        }`}
      >
        {value || "—"}
      </span>
    </div>
  );
}

function StageStatus({ status }) {
  const config = {
    complete: { color: "text-success", icon: CheckCircle2, label: "Completed" },
    passed: { color: "text-success", icon: CheckCircle2, label: "Passed" },
    processed: { color: "text-warning", icon: AlertTriangle, label: "Processed" },
    blocked: { color: "text-danger", icon: ShieldAlert, label: "Blocked" },
    skipped: { color: "text-text-dim", icon: XCircle, label: "Skipped" },
    not_reached: { color: "text-text-dim", icon: ChevronRight, label: "Not reached" },
  }[status] || { color: "text-text-dim", icon: ChevronRight, label: status };

  const Icon = config.icon;
  return (
    <div className={`flex items-center gap-1.5 text-[11px] font-mono ${config.color}`}>
      <Icon size={12} />
      {config.label}
    </div>
  );
}