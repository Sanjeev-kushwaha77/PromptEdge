import { useEffect, useMemo, useState } from "react";
import { Search, Plus, RefreshCw, Building2, AlertTriangle, CheckCircle2, XCircle } from "lucide-react";
import { getClients } from "../api";
import ClientCreateModal from "../components/ClientCreateModal";

export default function Clients() {
  const [clients, setClients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [search, setSearch] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const rows = await getClients();
      setClients(rows);
    } catch (err) {
      setError(err.message || "Failed to load clients");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const filtered = useMemo(() => {
    if (!search.trim()) return clients;
    const q = search.trim().toLowerCase();
    return clients.filter(
      (c) =>
        (c.client_id || "").toLowerCase().includes(q) ||
        (c.name || "").toLowerCase().includes(q) ||
        (c.allowed_models || "").toLowerCase().includes(q)
    );
  }, [clients, search]);

  const activeCount = clients.filter((c) => c.is_active).length;

  return (
    <div className="space-y-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">Clients</h1>
          <p className="text-xs text-text-muted mt-1">
            {clients.length} registered · {activeCount} active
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
            <Plus size={14} /> New Client
          </button>
        </div>
      </div>

      {/* Search */}
      <div className="bg-bg-surface border border-border-subtle rounded-lg p-4">
        <div className="relative">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-text-dim" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search clients by ID, name, or models…"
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
          <Building2 size={32} className="mx-auto mb-3 text-text-dim opacity-40" />
          <div className="text-text-primary font-semibold mb-1">
            {clients.length === 0 ? "No clients yet" : "No clients match your search"}
          </div>
          <div className="text-xs text-text-muted">
            {clients.length === 0
              ? "Create your first client to issue an API key."
              : "Try a different search term."}
          </div>
        </div>
      ) : (
        <div className="bg-bg-surface border border-border-subtle rounded-lg overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-[11px] text-text-muted uppercase font-mono border-b border-border-subtle">
                <th className="text-left py-2.5 px-3 font-semibold">ID</th>
                <th className="text-left py-2.5 px-3 font-semibold">Client ID</th>
                <th className="text-left py-2.5 px-3 font-semibold">Name</th>
                <th className="text-left py-2.5 px-3 font-semibold">Allowed Models</th>
                <th className="text-left py-2.5 px-3 font-semibold">Status</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((c) => (
                <tr key={c.id} className="border-b border-border-subtle/50 hover:bg-bg-hover transition-colors">
                  <td className="py-2.5 px-3 font-mono text-xs text-text-dim">{c.id}</td>
                  <td className="py-2.5 px-3 font-mono text-xs text-accent-cyan">{c.client_id}</td>
                  <td className="py-2.5 px-3 text-text-primary">{c.name}</td>
                  <td className="py-2.5 px-3 font-mono text-xs text-text-muted">{c.allowed_models}</td>
                  <td className="py-2.5 px-3 text-xs">
                    {c.is_active ? (
                      <span className="inline-flex items-center gap-1.5 text-success">
                        <CheckCircle2 size={12} /> Active
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 text-text-dim">
                        <XCircle size={12} /> Inactive
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {showCreate && (
        <ClientCreateModal
          onClose={() => setShowCreate(false)}
          onCreated={() => load()}
        />
      )}
    </div>
  );
}