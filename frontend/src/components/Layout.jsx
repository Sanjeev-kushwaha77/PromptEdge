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
  Activity,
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

  // Get current page title
  const currentPage =
    NAV_GROUPS.flatMap((g) => g.items).find((i) => i.to === location.pathname)?.label ||
    "Dashboard";

  return (
    <div className="min-h-screen flex bg-bg-primary text-text-primary">
      {/* SIDEBAR */}
      <aside
        className={`${
          collapsed ? "w-16" : "w-60"
        } bg-bg-surface border-r border-border-subtle flex flex-col transition-all duration-250 shrink-0`}
      >
        {/* Logo */}
        <div className="h-16 px-4 border-b border-border-subtle flex items-center">
          <PromptEdgeLogo size={32} showText={!collapsed} collapsed={collapsed} />
        </div>

        {/* Nav groups */}
        <nav className="flex-1 py-4 overflow-y-auto">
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
              <div className="space-y-0.5 px-2">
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
                        } px-3 py-2.5 rounded-md text-sm transition-all duration-150 relative ${
                          isActive
                            ? "bg-accent/10 text-accent border border-accent/30"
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

        {/* Collapse toggle */}
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="mx-2 my-2 px-3 py-2 rounded-md text-xs text-text-muted hover:text-accent hover:bg-bg-hover transition-colors flex items-center gap-2 justify-center"
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
          {!collapsed && <span className="font-mono">Collapse</span>}
        </button>

        {/* User profile */}
        <div className="p-2 border-t border-border-subtle">
          <div
            className={`flex items-center ${
              collapsed ? "justify-center" : "gap-3"
            } px-2 py-2 rounded-md`}
          >
            <div className="w-8 h-8 rounded-full bg-accent/20 border border-accent/40 flex items-center justify-center shrink-0">
              <User size={16} className="text-accent" />
            </div>
            {!collapsed && (
              <div className="flex-1 min-w-0">
                <div className="text-xs font-semibold text-text-primary truncate">
                  admin
                </div>
                <div className="text-[10px] text-text-muted font-mono">
                  Administrator
                </div>
              </div>
            )}
            {!collapsed && (
              <button
                onClick={handleLogout}
                className="text-text-muted hover:text-danger p-1.5 rounded hover:bg-danger/10 transition-colors"
                title="Logout"
              >
                <LogOut size={14} />
              </button>
            )}
          </div>
        </div>
      </aside>

      {/* MAIN */}
      <main className="flex-1 overflow-auto min-w-0">
        {/* Top bar */}
        <header className="h-16 border-b border-border-subtle px-6 flex items-center justify-between bg-bg-primary/80 backdrop-blur sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <h1 className="text-base font-semibold text-text-primary">
              {currentPage}
            </h1>
            <div className="text-xs text-text-dim font-mono hidden md:block">
              ·  PromptEdge SOC
            </div>
          </div>
          <div className="flex items-center gap-4">
            {/* Gateway status */}
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-success/10 border border-success/30">
              <span className="w-1.5 h-1.5 rounded-full bg-success animate-pulse-dot" />
              <span className="text-xs font-mono text-success">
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