import { useState } from "react";
import { createClient } from "../api";

export default function ClientCreateModal({ onClose, onCreated }) {
  const [clientId, setClientId] = useState("");
  const [name, setName] = useState("");
  const [allowedModels, setAllowedModels] = useState("*");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [created, setCreated] = useState(null);
  const [copied, setCopied] = useState(false);

  const handleCreate = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      const resp = await createClient({
        client_id: clientId.trim(),
        name: name.trim(),
        allowed_models: allowedModels.trim() || "*",
      });
      setCreated(resp);
      if (onCreated) onCreated();
    } catch (err) {
      setError(err.message || "Failed to create client");
    } finally {
      setSaving(false);
    }
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(created.api_key);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setError("Clipboard unavailable — copy manually");
    }
  };

  return (
    <div
      className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      onClick={created ? undefined : onClose}
    >
      <div
        className="bg-bg-card border border-border-subtle rounded-md w-full max-w-lg"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between p-4 border-b border-border-subtle">
          <div className="font-mono text-accent-green text-sm">
            {created ? "CLIENT CREATED" : "NEW CLIENT"}
          </div>
          <button
            onClick={onClose}
            className="text-text-muted hover:text-text-primary text-xl leading-none"
          >
            ×
          </button>
        </div>

        <div className="p-4">
          {!created && (
            <form onSubmit={handleCreate} className="space-y-3">
              <div>
                <label className="block text-xs text-text-muted mb-1 font-mono uppercase">
                  Client ID
                </label>
                <input
                  type="text"
                  value={clientId}
                  onChange={(e) => setClientId(e.target.value)}
                  required
                  placeholder="hr-portal"
                  className="w-full bg-bg-elevated border border-border-subtle rounded px-3 py-2 text-text-primary font-mono text-sm focus:outline-none focus:border-accent-green"
                />
              </div>

              <div>
                <label className="block text-xs text-text-muted mb-1 font-mono uppercase">
                  Name
                </label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                  placeholder="HR Portal"
                  className="w-full bg-bg-elevated border border-border-subtle rounded px-3 py-2 text-text-primary text-sm focus:outline-none focus:border-accent-green"
                />
              </div>

              <div>
                <label className="block text-xs text-text-muted mb-1 font-mono uppercase">
                  Allowed Models (* = all)
                </label>
                <input
                  type="text"
                  value={allowedModels}
                  onChange={(e) => setAllowedModels(e.target.value)}
                  className="w-full bg-bg-elevated border border-border-subtle rounded px-3 py-2 text-text-primary font-mono text-sm focus:outline-none focus:border-accent-green"
                />
              </div>

              {error && (
                <div className="text-danger text-xs bg-danger/10 border border-danger/30 rounded p-2">
                  ⚠ {error}
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={onClose}
                  className="text-xs text-text-muted hover:text-text-primary px-3 py-2"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="bg-accent-green text-bg-primary font-semibold rounded px-4 py-2 text-sm hover:bg-accent-green/90 transition-colors disabled:opacity-50"
                >
                  {saving ? "Creating…" : "Create Client"}
                </button>
              </div>
            </form>
          )}

          {created && (
            <div className="space-y-4">
              <div className="text-success text-sm">
                ✓ Client <span className="font-mono">{created.client_id}</span> created.
              </div>

              <div className="bg-warning/10 border border-warning/40 rounded p-3">
                <div className="text-warning text-xs font-mono uppercase mb-2">
                  ⚠ Save this API key — shown ONCE
                </div>
                <div className="bg-bg-primary border border-border-subtle rounded p-2 font-mono text-xs text-accent-green break-all">
                  {created.api_key}
                </div>
                <button
                  onClick={handleCopy}
                  className="mt-2 text-xs px-3 py-1.5 rounded border border-accent-green/40 text-accent-green hover:bg-accent-green/10 font-mono"
                >
                  {copied ? "✓ Copied" : "Copy"}
                </button>
                <div className="text-text-muted text-xs mt-2">
                  This key will not be shown again. Store it in a password manager.
                </div>
              </div>

              <div className="flex justify-end">
                <button
                  onClick={onClose}
                  className="bg-accent-green text-bg-primary font-semibold rounded px-4 py-2 text-sm hover:bg-accent-green/90"
                >
                  Done
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}