import { useEffect, useMemo, useState } from "react";
import { Plus, RefreshCw, KeyRound, AlertTriangle, X, Search, Clock, Trash2 } from "lucide-react";
import { getExceptions, deleteException, createException, getClients } from "../api";
import { useToast } from "../components/Toast";

const EXCEPTIONABLE_RULES = [
  "TOKENIZE_ON_PII_COMBINATION",
  "BLOCK_ON_PII_BUNDLE",
  "BLOCK_ON_SESSION_PII_BUNDLE",
];

function timeRemaining(expiresAt) {
  const ms = new Date(expiresAt).getTime() - Date.now();
  if (ms <= 0) return { text: "expired", expired: true };
  const days = Math.floor(ms / (1000 * 60 * 60 * 24));
  const hours = Math.floor((ms % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
  if (days > 0) return { text: `in ${days}d ${hours}h`, expired: false };
  return { text: `in ${hours}h`, expired: false };
}

export default function Exceptions() {
  const toast = useToast();
  const [exceptions, setExceptions] = useState([]);
  const [clients, setClients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [confirmRevoke, setConfirmRevoke] = useState(null); // exception to revoke
  const [search, setSearch] = useState("");

  // Create form
  const [clientId, setClientId] = useState("");
  const [ruleId, setRuleId] = useState(EXCEPTIONABLE_RULES[0]);
  const [reason, setReason] = useState("");
  const [days, setDays] = useState(7);
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [excs, cls] = await Promise.all([getExceptions(), getClients()]);
      setExceptions(excs);
      setClients(cls);
      if (!clientId && cls.length > 0) setClientId(cls[0].client_id);
    } catch (err) {
      setError(err.message || "Failed to load exceptions");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); /* eslint-disable-next-line */ }, []);

  const filtered = useMemo(() => {
    if (!search.trim()) return exceptions;
    const q = search.trim().toLowerCase();
    return exceptions.filter(
      (x) =>
        (x.client_id || "").toLowerCase().includes(q) ||
        (x.rule_id || "").toLowerCase().includes(q) ||
        (x.reason || "").toLowerCase().includes(q)
    );
  }, [exceptions, search]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      await createException({
        client_id: clientId,
        rule_id: ruleId,
        reason: reason || null,
        days: Number(days),
      });
      toast("Exception created", "success");
      setShowCreate(false);
      setReason("");
      setDays(7);
      await load();
    } catch (err) {
      setError(err.message || "Failed to create exception");
    } finally {
      setSaving(false);
    }
  };

  const handleConfirmRevoke = async () => {
    if (!confirmRevoke) return;
    try {
      await deleteException(confirmRevoke.id);
      toast("Exception revoked", "success");
      setConfirmRevoke(null);
      await load();
    } catch (err) {
      toast(err.message || "Failed to revoke", "error");
      setConfirmRevoke(null);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">Exceptions</h1>
          <p className="text-xs text-text-muted mt-1">
            {exceptions.length} active scoped allowlist{exceptions.length === 1 ? "" : "s"}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={load}
            className="text-xs font-mono px-3 py-2 rounded-md border border-border-subtle text-text-muted hover:text-accent hover:border-accent/40 transition-colors flex items-center gap-2"
          >
            <RefreshCw size={12} className={loading ? "animate-spin" : ""} />
            Refresh
          </button>
          <button
            onClick={() => setShowCreate(true)}
            className="text-xs font-mono px-3 py-2 rounded-md bg-accent text-bg-primary font-semibold hover:bg-accent-hover transition-colors flex items-center gap-1.5"
          >
            <Plus size={14} /> New Exception
          </button>
        </div>
      </div>

      <div className="bg-bg-surface border border-border-subtle rounded-lg p-4">
        <div className="relative">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-text-dim" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by client, rule, or reason…"
            className="w-full bg-bg-elevated border border-border-subtle rounded-md pl-9 pr-3 py-2 text-text-primary text-sm placeholder:text-text-dim focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/30 transition-all"
          />
        </div>
      </div>

      {error && (
        <div className="text-danger text-sm bg-danger/10 border border-danger/30 rounded-lg p-3 flex items-center gap-2">
          <AlertTriangle size={16} /> {error}
        </div>
      )}

      {loading ? (
        <div className="flex items-center gap-2 text-text-muted text-sm">
          <RefreshCw size={14} className="animate-spin" /> Loading…
        </div>
      ) : filtered.length === 0 ? (
        <div className="bg-bg-surface border border-border-subtle rounded-lg p-10 text-center">
          <KeyRound size={32} className="mx-auto mb-3 text-text-dim opacity-40" />
          <div className="text-text-primary font-semibold mb-1">
            {exceptions.length === 0 ? "No active exceptions" : "No exceptions match your search"}
          </div>
          <div className="text-xs text-text-muted max-w-md mx-auto">
            {exceptions.length === 0
              ? "Mark a false positive on an event (Events page) to auto-create a scoped exception, or click New Exception."
              : "Try a different search term."}
          </div>
        </div>
      ) : (
        <div className="bg-bg-surface border border-border-subtle rounded-lg overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-[11px] text-text-muted uppercase font-mono border-b border-border-subtle">
                <th className="text-left py-2.5 px-3 font-semibold">ID</th>
                <th className="text-left py-2.5 px-3 font-semibold">Client</th>
                <th className="text-left py-2.5 px-3 font-semibold">Rule</th>
                <th className="text-left py-2.5 px-3 font-semibold">Created By</th>
                <th className="text-left py-2.5 px-3 font-semibold">Expires</th>
                <th className="text-left py-2.5 px-3 font-semibold">Status</th>
                <th className="text-right py-2.5 px-3 font-semibold"></th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((x) => {
                const rem = timeRemaining(x.expires_at);
                return (
                  <tr key={x.id} className="border-b border-border-subtle/50 hover:bg-bg-hover transition-colors">
                    <td className="py-2.5 px-3 font-mono text-xs text-text-dim">{x.id}</td>
                    <td className="py-2.5 px-3 font-mono text-xs text-accent-cyan">{x.client_id}</td>
                    <td className="py-2.5 px-3">
                      <span className="text-[11px] px-2 py-0.5 rounded border border-accent/30 bg-accent/10 text-accent font-mono">
                        {x.rule_id}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-xs text-text-muted">{x.created_by || "—"}</td>
                    <td className="py-2.5 px-3 font-mono text-xs text-text-muted">
                      {new Date(x.expires_at).toLocaleString()}
                    </td>
                    <td className="py-2.5 px-3 text-xs font-mono">
                      {rem.expired ? (
                        <span className="text-danger">● expired</span>
                      ) : (
                        <span className="text-success inline-flex items-center gap-1">
                          <Clock size={11} /> {rem.text}
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 px-3 text-right">
                      <button
                        onClick={() => setConfirmRevoke(x)}
                        className="text-xs px-2.5 py-1 rounded border border-danger/40 text-danger hover:bg-danger/10 font-mono inline-flex items-center gap-1.5 transition-colors"
                      >
                        <Trash2 size={11} /> Revoke
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* Create modal */}
      {showCreate && (
        <div
          className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4 animate-fade-in"
          onClick={() => setShowCreate(false)}
        >
          <div
            className="bg-bg-surface border border-border-subtle rounded-lg w-full max-w-lg shadow-card"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between p-4 border-b border-border-subtle">
              <div className="font-mono text-accent text-sm font-semibold tracking-wide">
                NEW EXCEPTION
              </div>
              <button onClick={() => setShowCreate(false)} className="text-text-muted hover:text-text-primary">
                <X size={18} />
              </button>
            </div>
            <form onSubmit={handleCreate} className="p-5 space-y-4">
              <div>
                <label className="block text-[11px] text-text-muted mb-1.5 font-mono uppercase tracking-wider">Client</label>
                <select
                  value={clientId}
                  onChange={(e) => setClientId(e.target.value)}
                  className="w-full bg-bg-elevated border border-border-subtle rounded-md px-3 py-2 text-text-primary font-mono text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/30"
                  required
                >
                  {clients.map((c) => (
                    <option key={c.client_id} value={c.client_id}>
                      {c.client_id} — {c.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] text-text-muted mb-1.5 font-mono uppercase tracking-wider">Rule</label>
                <select
                  value={ruleId}
                  onChange={(e) => setRuleId(e.target.value)}
                  className="w-full bg-bg-elevated border border-border-subtle rounded-md px-3 py-2 text-text-primary font-mono text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/30"
                >
                  {EXCEPTIONABLE_RULES.map((r) => (
                    <option key={r} value={r}>{r}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] text-text-muted mb-1.5 font-mono uppercase tracking-wider">Reason</label>
                <textarea
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  rows={2}
                  className="w-full bg-bg-elevated border border-border-subtle rounded-md px-3 py-2 text-text-primary text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/30"
                />
              </div>
              <div>
                <label className="block text-[11px] text-text-muted mb-1.5 font-mono uppercase tracking-wider">Days until expiry</label>
                <input
                  type="number"
                  min={1}
                  max={90}
                  value={days}
                  onChange={(e) => setDays(e.target.value)}
                  className="w-full bg-bg-elevated border border-border-subtle rounded-md px-3 py-2 text-text-primary font-mono text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/30"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreate(false)}
                  className="text-xs text-text-muted hover:text-text-primary px-4 py-2 rounded-md hover:bg-bg-hover transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="bg-accent text-bg-primary font-semibold rounded-md px-5 py-2 text-sm hover:bg-accent-hover transition-colors disabled:opacity-50"
                >
                  {saving ? "Creating…" : "Create"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Revoke confirm modal */}
      {confirmRevoke && (
        <div
          className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4 animate-fade-in"
          onClick={() => setConfirmRevoke(null)}
        >
          <div
            className="bg-bg-surface border border-danger/40 rounded-lg w-full max-w-md shadow-card"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="p-5">
              <div className="flex items-start gap-3 mb-4">
                <div className="w-10 h-10 rounded-full bg-danger/15 border border-danger/40 flex items-center justify-center shrink-0">
                  <Trash2 size={18} className="text-danger" />
                </div>
                <div>
                  <div className="font-semibold text-text-primary">Revoke this exception?</div>
                  <div className="text-xs text-text-muted mt-1">
                    The client will lose its scoped allowlist for this rule. Future matching requests will be blocked again.
                  </div>
                </div>
              </div>
              <div className="bg-bg-elevated border border-border-subtle rounded p-3 text-xs font-mono space-y-1 mb-4">
                <div><span className="text-text-muted">Client:</span> <span className="text-accent-cyan">{confirmRevoke.client_id}</span></div>
                <div><span className="text-text-muted">Rule:</span> <span className="text-text-primary">{confirmRevoke.rule_id}</span></div>
              </div>
              <div className="flex justify-end gap-2">
                <button
                  onClick={() => setConfirmRevoke(null)}
                  className="text-xs text-text-muted hover:text-text-primary px-4 py-2 rounded-md hover:bg-bg-hover transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={handleConfirmRevoke}
                  className="text-xs bg-danger text-white font-semibold rounded-md px-5 py-2 hover:bg-danger/80 transition-colors"
                >
                  Yes, revoke
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}