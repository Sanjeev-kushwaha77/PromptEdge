import { useState } from "react";
import { NavLink, useNavigate, useLocation } from "react-router-dom";
import {
  LayoutDashboard,
  ShieldAlert,
  Building2,
  KeyRound,
  ChevronLeft,
  ChevronRight,
  LogOut,
  User,
} from "lucide-react";
import { clearToken } from "../api";
import PromptEdgeLogo from "./PromptEdgeLogo";

const NAV_GROUPS = [
  {
    label: "Monitoring",
    items: [
      { to: "/dashboard", label: "Overview", icon: LayoutDashboard },
      { to: "/events", label: "Security Events", icon: ShieldAlert },
    ],
  },
  {
    label: "Configuration",
    items: [
      { to: "/clients", label: "Clients", icon: Building2 },
      { to: "/exceptions", label: "Exceptions", icon: KeyRound },
    ],
  },
];

export default function Layout({ children }) {
  const navigate = useNavigate();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);

  const handleLogout = () => {
    clearToken();
    navigate("/login");
  };

  const currentPage =
    NAV_GROUPS.flatMap((g) => g.items).find((i) => i.to === location.pathname)
      ?.label || "Dashboard";

  return (
    <div className="min-h-screen flex bg-bg-primary text-text-primary">
      {/* SIDEBAR — fixed width, footer pinned at bottom */}
      <aside
        className={`${
          collapsed ? "w-16" : "w-56"
        } bg-bg-surface border-r border-border-subtle flex flex-col transition-all duration-250 shrink-0 h-screen sticky top-0`}
      >
        {/* Brand + Collapse toggle row */}
        <div className="h-14 px-3 border-b border-border-subtle flex items-center justify-between shrink-0">
          <div className="flex items-center gap-2 overflow-hidden">
            <PromptEdgeLogo size={28} showText={!collapsed} collapsed={collapsed} />
          </div>
          <button
            onClick={() => setCollapsed(!collapsed)}
            className="p-1.5 rounded-md text-text-muted hover:text-accent hover:bg-bg-hover transition-colors shrink-0"
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
          </button>
        </div>

        {/* Nav — scrollable if needed */}
        <nav className="flex-1 overflow-y-auto py-4">
          {NAV_GROUPS.map((group) => (
            <div key={group.label} className="mb-4">
              {!collapsed && (
                <div className="px-4 mb-2 text-[10px] text-text-dim font-mono uppercase tracking-wider">
                  {group.label}
                </div>
              )}
              {collapsed && (
                <div className="mx-3 mb-2 border-t border-border-subtle" />
              )}
              <div className="space-y-0.5 px-1.5">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      title={collapsed ? item.label : undefined}
                      className={({ isActive }) =>
                        `flex items-center ${
                          collapsed ? "justify-center" : "gap-3"
                        } px-3 py-2.5 rounded-md text-sm transition-all duration-200 relative ${
                          isActive
                            ? "bg-accent/10 text-accent border border-accent/30 shadow-[0_0_12px_rgba(36,230,172,0.12)]"
                            : "text-text-muted hover:text-text-primary hover:bg-bg-hover border border-transparent"
                        }`
                      }
                    >
                      {({ isActive }) => (
                        <>
                          {isActive && !collapsed && (
                            <span className="absolute left-0 top-1/2 -translate-y-1/2 w-0.5 h-4 bg-accent rounded-r" />
                          )}
                          <Icon size={18} strokeWidth={2} className="shrink-0" />
                          {!collapsed && (
                            <span className="font-medium">{item.label}</span>
                          )}
                        </>
                      )}
                    </NavLink>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        {/* Footer — always visible, pinned at bottom */}
        <div className="border-t border-border-subtle p-2 shrink-0">
          {collapsed ? (
            // Collapsed: only avatar + tiny logout
            <div className="flex flex-col items-center gap-2">
              <div
                className="w-9 h-9 rounded-full bg-accent/20 border border-accent/40 flex items-center justify-center"
                title="admin · Administrator"
              >
                <User size={16} className="text-accent" />
              </div>
              <button
                onClick={handleLogout}
                className="p-1.5 rounded-md text-text-muted hover:text-danger hover:bg-danger/10 transition-colors"
                title="Logout"
              >
                <LogOut size={14} />
              </button>
            </div>
          ) : (
            // Expanded: avatar + name + logout
            <div className="flex items-center gap-3 px-2 py-2 rounded-md">
              <div className="w-9 h-9 rounded-full bg-accent/20 border border-accent/40 flex items-center justify-center shrink-0">
                <User size={16} className="text-accent" />
              </div>
              <div className="flex-1 min-w-0">
                <div className="text-xs font-semibold text-text-primary truncate">
                  admin
                </div>
                <div className="text-[10px] text-text-muted font-mono">
                  Administrator
                </div>
              </div>
              <button
                onClick={handleLogout}
                className="p-1.5 rounded-md text-text-muted hover:text-danger hover:bg-danger/10 transition-colors shrink-0"
                title="Logout"
              >
                <LogOut size={14} />
              </button>
            </div>
          )}
        </div>
      </aside>

      {/* MAIN */}
      <main className="flex-1 overflow-auto min-w-0">
        {/* Top bar */}
        <header className="h-14 border-b border-border-subtle px-6 flex items-center justify-between bg-bg-primary/80 backdrop-blur sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <h1 className="text-base font-semibold text-text-primary">
              {currentPage}
            </h1>
            <div className="text-xs text-text-dim font-mono hidden md:block">
              · PromptEdge SOC
            </div>
          </div>
          <div className="flex items-center gap-4">
            {/* Gateway online pill — animate-ping dot + shimmer sweep */}
            <div className="relative overflow-hidden flex items-center gap-2 px-3 py-1.5 rounded-full bg-success/10 border border-success/30 shadow-[0_0_12px_rgba(52,211,153,0.15)]">
              {/* Shimmer sweep — moving light */}
              <div
                className="absolute inset-0 -translate-x-full animate-[shimmer-sweep_3s_ease-in-out_infinite]"
                style={{
                  background:
                    "linear-gradient(90deg, transparent, rgba(52,211,153,0.25), transparent)",
                }}
              />
              {/* Pulsing dot */}
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-success opacity-75" />
                <span className="relative inline-flex rounded-full h-2 w-2 bg-success" />
              </span>
              <span className="relative text-xs font-mono text-success">
                Gateway online
              </span>
            </div>
          </div>
        </header>

        {/* Content */}
        <div className="p-6 animate-fade-in">{children}</div>
      </main>
    </div>
  );
}