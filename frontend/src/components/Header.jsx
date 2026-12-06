import { Activity, BarChart3, Lock, LogIn, LogOut, Moon, Sun, Terminal, User } from "lucide-react";
import BrandLogo from "./BrandLogo";

export default function Header({
  activeTab,
  setActiveTab,
  health,
  backendOnline,
  user,
  onOpenAuth,
  onLogout,
  onGoHome,
  theme,
  onToggleTheme,
}) {
  const zeroEgress = health?.llm?.zero_egress;
  const sandboxLabel =
    health?.sandbox_mode === "docker" ? "Docker Sandbox" : "Isolated Sandbox";

  return (
    <header className="topbar">
      <div className="topbar-left">
        <BrandLogo onClick={onGoHome} />

        <nav className="nav-tabs" aria-label="Dashboard Navigation">
          <button
            className={`nav-tab ${activeTab === "debugger" ? "active" : ""}`}
            onClick={() => setActiveTab("debugger")}
          >
            <Terminal size={15} />
            Code Debugger
          </button>
          <button
            className={`nav-tab ${activeTab === "history" ? "active" : ""}`}
            onClick={() => setActiveTab("history")}
          >
            <BarChart3 size={15} />
            Run History &amp; Metrics
          </button>
          <button
            className={`nav-tab ${activeTab === "security" ? "active" : ""}`}
            onClick={() => setActiveTab("security")}
          >
            <Lock size={15} />
            Security &amp; Privacy
          </button>
        </nav>
      </div>

      <div className="topbar-right">
        <div className={`pill ${backendOnline ? "pill-emerald" : "pill-coral"}`}>
          <span className="dot" />
          {backendOnline ? "API Online" : "API Offline"}
        </div>

        {health && (
          <>
            <div className="pill pill-neutral" title="Execution isolation mode">
              <Activity size={13} />
              {sandboxLabel}
            </div>
            <div
              className={`pill ${zeroEgress ? "pill-emerald" : "pill-amber"}`}
              title={health.llm?.privacy_label}
            >
              <Lock size={13} />
              {zeroEgress
                ? `Local (${health.llm?.model})`
                : `${health.llm?.provider} + Scrubbed`}
            </div>
          </>
        )}

        <button
          type="button"
          className="theme-btn"
          onClick={onToggleTheme}
          aria-label="Toggle Light/Dark theme"
          title={theme === "dark" ? "Switch to Light mode" : "Switch to Dark mode"}
        >
          {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
        </button>

        {user ? (
          <div className="user-chip">
            <User size={13} />
            <span>{user.username}</span>
            <button
              className="user-logout-btn"
              onClick={onLogout}
              title="Sign out (reverts to Guest Zero-Retention)"
            >
              <LogOut size={13} />
            </button>
          </div>
        ) : (
          <button className="btn-auth" onClick={onOpenAuth}>
            <LogIn size={14} />
            Sign In
          </button>
        )}
      </div>
    </header>
  );
}
