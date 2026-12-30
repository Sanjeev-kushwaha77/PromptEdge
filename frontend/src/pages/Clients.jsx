import { useEffect, useState } from "react";
import { getClients } from "../api";
import ClientCreateModal from "../components/ClientCreateModal";

export default function Clients() {
  const [clients, setClients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showCreate, setShowCreate] = useState(false);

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

  useEffect(() => {
    load();
  }, []);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-semibold">Clients</h1>
        <button
          onClick={() => setShowCreate(true)}
          className="text-xs font-mono px-3 py-2 border border-accent-green/40 text-accent-green hover:bg-accent-green/10 rounded transition-colors"
        >
          + New Client
        </button>
      </div>

      {error && (
        <div className="text-danger text-sm bg-danger/10 border border-danger/30 rounded p-3 mb-4">
          ⚠ {error}
        </div>
      )}

      {loading ? (
        <div className="text-text-muted text-sm">Loading…</div>
      ) : (
        <div className="bg-bg-card border border-border-subtle rounded overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-xs text-text-muted uppercase font-mono border-b border-border-subtle">
                <th className="text-left py-2 px-3">ID</th>
                <th className="text-left py-2 px-3">Client ID</th>
                <th className="text-left py-2 px-3">Name</th>
                <th className="text-left py-2 px-3">Allowed Models</th>
                <th className="text-left py-2 px-3">Active</th>
              </tr>
            </thead>
            <tbody>
              {clients.map((c) => (
                <tr key={c.id} className="border-b border-border-subtle/50 hover:bg-bg-elevated">
                  <td className="py-2 px-3 font-mono text-xs text-text-muted">{c.id}</td>
                  <td className="py-2 px-3 font-mono text-xs text-accent-cyan">{c.client_id}</td>
                  <td className="py-2 px-3">{c.name}</td>
                  <td className="py-2 px-3 font-mono text-xs text-text-muted">{c.allowed_models}</td>
                  <td className="py-2 px-3 text-xs">
                    {c.is_active ? (
                      <span className="text-success">● active</span>
                    ) : (
                      <span className="text-text-muted">○ inactive</span>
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