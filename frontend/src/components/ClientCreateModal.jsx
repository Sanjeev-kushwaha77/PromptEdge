import { useState } from "react";
import { AlertCircle, Copy, Check, X } from "lucide-react";
import { createClient } from "../api";
import { useToast } from "./Toast";

export default function ClientCreateModal({ onClose, onCreated }) {
  const toast = useToast();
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
      toast(`Client '${resp.client_id}' created`, "success");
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
      toast("API key copied to clipboard", "success");
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setError("Clipboard unavailable — copy manually");
    }
  };

  return (
    <div
      className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4 animate-fade-in"
      onClick={created ? undefined : onClose}
    >
      <div
        className="bg-bg-surface border border-border-subtle rounded-lg w-full max-w-lg shadow-card"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between p-4 border-b border-border-subtle">
          <div className="font-mono text-accent text-sm font-semibold tracking-wide">
            {created ? "CLIENT CREATED" : "NEW CLIENT"}
          </div>
          <button
            onClick={onClose}
            className="text-text-muted hover:text-text-primary transition-colors"
          >
            <X size={18} />
          </button>
        </div>

        <div className="p-5">
          {!created ? (
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="block text-[11px] text-text-muted mb-1.5 font-mono uppercase tracking-wider">
                  Client ID <span className="text-danger">*</span>
                </label>
                <input
                  type="text"
                  value={clientId}
                  onChange={(e) => setClientId(e.target.value)}
                  required
                  placeholder="hr-portal"
                  className="w-full bg-bg-elevated border border-border-subtle rounded-md px-3 py-2 text-text-primary font-mono text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/30 transition-all"
                />
              </div>

              <div>
                <label className="block text-[11px] text-text-muted mb-1.5 font-mono uppercase tracking-wider">
                  Name <span className="text-danger">*</span>
                </label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                  placeholder="HR Portal"
                  className="w-full bg-bg-elevated border border-border-subtle rounded-md px-3 py-2 text-text-primary text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/30 transition-all"
                />
              </div>

              <div>
                <label className="block text-[11px] text-text-muted mb-1.5 font-mono uppercase tracking-wider">
                  Allowed Models (* = all)
                </label>
                <input
                  type="text"
                  value={allowedModels}
                  onChange={(e) => setAllowedModels(e.target.value)}
                  className="w-full bg-bg-elevated border border-border-subtle rounded-md px-3 py-2 text-text-primary font-mono text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/30 transition-all"
                />
              </div>

              {error && (
                <div className="text-danger text-xs bg-danger/10 border border-danger/30 rounded-md p-2.5 flex items-center gap-2">
                  <AlertCircle size={14} /> {error}
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={onClose}
                  className="text-xs text-text-muted hover:text-text-primary px-4 py-2 rounded-md hover:bg-bg-hover transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="bg-accent text-bg-primary font-semibold rounded-md px-5 py-2 text-sm hover:bg-accent-hover transition-colors disabled:opacity-50"
                >
                  {saving ? "Creating…" : "Create Client"}
                </button>
              </div>
            </form>
          ) : (
            <div className="space-y-4">
              <div className="text-success text-sm flex items-center gap-2">
                ✓ Client <span className="font-mono font-semibold">{created.client_id}</span> created
              </div>

              <div className="bg-warning/10 border border-warning/40 rounded-md p-4">
                <div className="text-warning text-[11px] font-mono uppercase tracking-wider mb-2 font-semibold">
                  ⚠ Save this API key — shown once
                </div>
                <div className="bg-bg-primary border border-border-subtle rounded px-3 py-2.5 font-mono text-xs text-accent break-all">
                  {created.api_key}
                </div>
                <button
                  onClick={handleCopy}
                  className="mt-3 text-xs px-3 py-1.5 rounded-md border border-accent/40 text-accent hover:bg-accent/10 font-mono flex items-center gap-1.5 transition-colors"
                >
                  {copied ? <Check size={12} /> : <Copy size={12} />}
                  {copied ? "Copied" : "Copy key"}
                </button>
                <div className="text-text-muted text-[11px] mt-2.5">
                  This key will not be shown again. Store it in a secure location.
                </div>
              </div>

              <div className="flex justify-end pt-2">
                <button
                  onClick={onClose}
                  className="bg-accent text-bg-primary font-semibold rounded-md px-5 py-2 text-sm hover:bg-accent-hover transition-colors"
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