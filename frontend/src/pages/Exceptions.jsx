import { useEffect, useState } from "react";
import { getExceptions, deleteException, createException, getClients } from "../api";

const EXCEPTIONABLE_RULES = [
  "TOKENIZE_ON_PII_COMBINATION",
  "BLOCK_ON_PII_BUNDLE",
  "BLOCK_ON_SESSION_PII_BUNDLE",
];

export default function Exceptions() {
  const [exceptions, setExceptions] = useState([]);
  const [clients, setClients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showCreate, setShowCreate] = useState(false);

  // Create form fields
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
      if (!clientId && cls.length > 0) {
        setClientId(cls[0].client_id);
      }
    } catch (err) {
      setError(err.message || "Failed to load exceptions");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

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

  const handleRevoke = async (id) => {
    if (!confirm("Revoke this exception?")) return;
    setError("");
    try {
      await deleteException(id);
      await load();
    } catch (err) {
      setError(err.message || "Failed to revoke");
    }
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-semibold">Active Exceptions</h1>
        <button
          onClick={() => setShowCreate(true)}
          className="text-xs font-mono px-3 py-2 border border-accent-green/40 text-accent-green hover:bg-accent-green/10 rounded transition-colors"
        >
          + New Exception
        </button>
      </div>

      {error && (
        <div className="text-danger text-sm bg-danger/10 border border-danger/30 rounded p-3 mb-4">
          ⚠ {error}
        </div>
      )}

      {loading ? (
        <div className="text-text-muted text-sm">Loading…</div>
      ) : exceptions.length === 0 ? (
        <div className="bg-bg-card border border-border-subtle rounded p-6 text-text-muted text-sm">
          No active exceptions. Mark a false positive on an event (Events page) to create one automatically.
        </div>
      ) : (
        <div className="bg-bg-card border border-border-subtle rounded overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-xs text-text-muted uppercase font-mono border-b border-border-subtle">
                <th className="text-left py-2 px-3">ID</th>
                <th className="text-left py-2 px-3">Client</th>
                <th className="text-left py-2 px-3">Rule</th>
                <th className="text-left py-2 px-3">Created By</th>
                <th className="text-left py-2 px-3">Expires</th>
                <th className="text-left py-2 px-3"></th>
              </tr>
            </thead>
            <tbody>
              {exceptions.map((x) => (
                <tr key={x.id} className="border-b border-border-subtle/50 hover:bg-bg-elevated">
                  <td className="py-2 px-3 font-mono text-xs text-text-muted">{x.id}</td>
                  <td className="py-2 px-3 font-mono text-xs text-accent-cyan">{x.client_id}</td>
                  <td className="py-2 px-3 font-mono text-xs">{x.rule_id}</td>
                  <td className="py-2 px-3 text-xs text-text-muted">{x.created_by || "—"}</td>
                  <td className="py-2 px-3 font-mono text-xs">
                    {new Date(x.expires_at).toLocaleString()}
                  </td>
                  <td className="py-2 px-3 text-right">
                    <button
                      onClick={() => handleRevoke(x.id)}
                      className="text-xs px-2 py-1 rounded border border-danger/40 text-danger hover:bg-danger/10 font-mono"
                    >
                      Revoke
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {showCreate && (
        <div
          className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4"
          onClick={() => setShowCreate(false)}
        >
          <div
            className="bg-bg-card border border-border-subtle rounded-md w-full max-w-lg"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between p-4 border-b border-border-subtle">
              <div className="font-mono text-accent-green text-sm">NEW EXCEPTION</div>
              <button
                onClick={() => setShowCreate(false)}
                className="text-text-muted hover:text-text-primary text-xl leading-none"
              >
                ×
              </button>
            </div>
            <form onSubmit={handleCreate} className="p-4 space-y-3">
              <div>
                <label className="block text-xs text-text-muted mb-1 font-mono uppercase">
                  Client
                </label>
                <select
                  value={clientId}
                  onChange={(e) => setClientId(e.target.value)}
                  className="w-full bg-bg-elevated border border-border-subtle rounded px-3 py-2 text-text-primary font-mono text-sm focus:outline-none focus:border-accent-green"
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
                <label className="block text-xs text-text-muted mb-1 font-mono uppercase">
                  Rule
                </label>
                <select
                  value={ruleId}
                  onChange={(e) => setRuleId(e.target.value)}
                  className="w-full bg-bg-elevated border border-border-subtle rounded px-3 py-2 text-text-primary font-mono text-sm focus:outline-none focus:border-accent-green"
                >
                  {EXCEPTIONABLE_RULES.map((r) => (
                    <option key={r} value={r}>{r}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs text-text-muted mb-1 font-mono uppercase">
                  Reason
                </label>
                <textarea
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  rows={2}
                  className="w-full bg-bg-elevated border border-border-subtle rounded px-3 py-2 text-text-primary text-sm focus:outline-none focus:border-accent-green"
                />
              </div>

              <div>
                <label className="block text-xs text-text-muted mb-1 font-mono uppercase">
                  Days until expiry
                </label>
                <input
                  type="number"
                  min={1}
                  max={90}
                  value={days}
                  onChange={(e) => setDays(e.target.value)}
                  className="w-full bg-bg-elevated border border-border-subtle rounded px-3 py-2 text-text-primary font-mono text-sm focus:outline-none focus:border-accent-green"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreate(false)}
                  className="text-xs text-text-muted hover:text-text-primary px-3 py-2"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="bg-accent-green text-bg-primary font-semibold rounded px-4 py-2 text-sm hover:bg-accent-green/90 disabled:opacity-50"
                >
                  {saving ? "Creating…" : "Create"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}