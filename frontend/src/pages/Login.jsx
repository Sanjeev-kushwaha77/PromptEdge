import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { login } from "../api";

export default function Login() {
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("admin123");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(username, password);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-bg-primary flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="font-mono text-4xl font-bold text-accent-green mb-2">
            ⬢ PromptEdge
          </div>
          <div className="text-text-muted text-sm">
            Enterprise AI Security Gateway
          </div>
        </div>

        {/* Login card */}
        <div className="bg-bg-card border border-border-subtle rounded-md p-6 shadow-glow-green">
          <h2 className="text-lg font-semibold mb-4 text-text-primary">
            Sign in to SOC Dashboard
          </h2>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs text-text-muted mb-2 font-mono uppercase">
                Username
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full bg-bg-elevated border border-border-subtle rounded px-3 py-2 text-text-primary font-mono text-sm focus:outline-none focus:border-accent-green"
                required
              />
            </div>

            <div>
              <label className="block text-xs text-text-muted mb-2 font-mono uppercase">
                Password
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-bg-elevated border border-border-subtle rounded px-3 py-2 text-text-primary font-mono text-sm focus:outline-none focus:border-accent-green"
                required
              />
            </div>

            {error && (
              <div className="text-danger text-xs font-mono bg-danger/10 border border-danger/30 rounded px-3 py-2">
                ⚠ {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-accent-green text-bg-primary font-semibold rounded py-2 text-sm hover:bg-accent-green/90 transition-colors disabled:opacity-50"
            >
              {loading ? "Authenticating..." : "Sign In"}
            </button>
          </form>

          <div className="mt-4 pt-4 border-t border-border-subtle text-xs text-text-muted font-mono">
            Default credentials: <span className="text-accent-cyan">admin</span> / <span className="text-accent-cyan">admin123</span>
          </div>
        </div>
      </div>
    </div>
  );
}