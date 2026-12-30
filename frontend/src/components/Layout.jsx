import { NavLink, useNavigate } from "react-router-dom";
import { clearToken } from "../api";

const navItems = [
  { to: "/dashboard", label: "Dashboard", icon: "📊" },
  { to: "/events", label: "Events", icon: "⚡" },
  { to: "/clients", label: "Clients", icon: "🏢" },
  { to: "/exceptions", label: "Exceptions", icon: "🎫" },
];

export default function Layout({ children }) {
  const navigate = useNavigate();

  const handleLogout = () => {
    clearToken();
    navigate("/login");
  };

  return (
    <div className="min-h-screen flex bg-bg-primary text-text-primary">
      {/* Sidebar */}
      <aside className="w-56 bg-bg-card border-r border-border-subtle flex flex-col">
        {/* Logo */}
        <div className="p-4 border-b border-border-subtle">
          <div className="font-mono font-bold text-accent-green text-lg">
            ⬢ PromptEdge
          </div>
          <div className="text-xs text-text-muted mt-1">AI Security Gateway</div>
        </div>

        {/* Nav */}
        <nav className="flex-1 py-2">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-4 py-3 text-sm transition-colors border-l-2 ${
                  isActive
                    ? "border-accent-green bg-accent-green/10 text-accent-green"
                    : "border-transparent text-text-muted hover:text-text-primary hover:bg-bg-elevated"
                }`
              }
            >
              <span className="text-base">{item.icon}</span>
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        {/* Bottom logout */}
        <div className="p-3 border-t border-border-subtle">
          <button
            onClick={handleLogout}
            className="w-full text-xs text-text-muted hover:text-danger transition-colors py-2"
          >
            ← Logout
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-auto">
        {/* Top bar */}
        <header className="h-12 border-b border-border-subtle px-6 flex items-center justify-between bg-bg-primary/70 backdrop-blur">
          <div className="text-xs text-text-muted font-mono">
            PROMPTEDGE <span className="text-accent-green">●</span> SOC DASHBOARD
          </div>
          <div className="text-xs text-text-muted font-mono">
            admin@promptedge
          </div>
        </header>

        <div className="p-6">{children}</div>
      </main>
    </div>
  );
}