import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { LogIn, AlertCircle } from "lucide-react";
import { login } from "../api";
import PromptEdgeLogo from "../components/PromptEdgeLogo";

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
    <div className="min-h-screen bg-bg-primary flex items-center justify-center p-4 relative overflow-hidden">
      {/* Subtle grid bg */}
      <div
        className="absolute inset-0 opacity-[0.03]"
        style={{
          backgroundImage: `linear-gradient(#24E6AC 1px, transparent 1px), linear-gradient(90deg, #24E6AC 1px, transparent 1px)`,
          backgroundSize: "40px 40px",
        }}
      />

      <div className="w-full max-w-md relative z-10">
        {/* Logo */}
        <div className="flex justify-center mb-10">
          <PromptEdgeLogo size={48} showText={true} />
        </div>

        {/* Card */}
        <div className="bg-bg-surface border border-border-subtle rounded-lg p-8 shadow-card">
          <h2 className="text-lg font-semibold mb-1 text-text-primary">
            Sign in
          </h2>
          <p className="text-xs text-text-muted mb-6 font-mono">
            SOC Dashboard · Admin Access
          </p>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs text-text-muted mb-2 font-mono uppercase tracking-wider">
                Username
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full bg-bg-elevated border border-border-subtle rounded-md px-3 py-2.5 text-text-primary font-mono text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/30 transition-all"
                required
              />
            </div>

            <div>
              <label className="block text-xs text-text-muted mb-2 font-mono uppercase tracking-wider">
                Password
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-bg-elevated border border-border-subtle rounded-md px-3 py-2.5 text-text-primary font-mono text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/30 transition-all"
                required
              />
            </div>

            {error && (
              <div className="text-danger text-xs font-mono bg-danger/10 border border-danger/30 rounded-md px-3 py-2.5 flex items-center gap-2">
                <AlertCircle size={14} />
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-accent text-bg-primary font-semibold rounded-md py-2.5 text-sm hover:bg-accent-hover transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 shadow-glow-accent hover:shadow-glow-accent-strong"
            >
              {loading ? (
                "Authenticating…"
              ) : (
                <>
                  <LogIn size={16} />
                  Sign In
                </>
              )}
            </button>
          </form>

          <div className="mt-6 pt-4 border-t border-border-subtle text-xs text-text-muted font-mono flex items-center justify-between">
            <span>Default credentials:</span>
            <span className="text-accent">admin / admin123</span>
          </div>
        </div>

        <div className="mt-6 text-center text-[10px] text-text-dim font-mono uppercase tracking-widest">
          Enterprise AI Security Gateway
        </div>
      </div>
    </div>
  );
}