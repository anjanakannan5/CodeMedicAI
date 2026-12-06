import { Activity, BarChart3, Lock, LogIn, LogOut, Stethoscope, User } from "lucide-react";
import BrandLogo from "./BrandLogo";

export default function Header({
  activeTab,
  setActiveTab,
  health,
  backendOnline,
  user,
  onOpenAuth,
  onLogout,
}) {
  const zeroEgress = health?.llm?.zero_egress;
  const sandboxLabel =
    health?.sandbox_mode === "docker" ? "Docker Quarantine" : "Isolated Sandbox";

  return (
    <header className="topbar">
      <div className="topbar-left">
        <BrandLogo />

        <nav className="nav-tabs" aria-label="Primary Navigation">
          <button
            className={`nav-tab ${activeTab === "debugger" ? "active" : ""}`}
            onClick={() => setActiveTab("debugger")}
          >
            <Stethoscope size={15} />
            Triage Bench
          </button>
          <button
            className={`nav-tab ${activeTab === "history" ? "active" : ""}`}
            onClick={() => setActiveTab("history")}
          >
            <BarChart3 size={15} />
            Case History &amp; Vitals
          </button>
          <button
            className={`nav-tab ${activeTab === "security" ? "active" : ""}`}
            onClick={() => setActiveTab("security")}
          >
            <Lock size={15} />
            Sterile Sandbox
          </button>
        </nav>
      </div>

      <div className="topbar-right">
        <div className={`pill ${backendOnline ? "pill-emerald" : "pill-coral"}`}>
          <span className="dot" />
          {backendOnline ? "Lab Online" : "Lab Offline"}
        </div>

        {health && (
          <>
            <div className="pill pill-navy" title="Execution isolation mode">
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

        {user ? (
          <div className="user-chip">
            <User size={13} />
            <span>@{user.username}</span>
            <button
              className="user-logout-btn"
              onClick={onLogout}
              title="Sign out (reverts to Guest Zero-Retention)"
            >
              <LogOut size={13} />
            </button>
          </div>
        ) : (
          <button className="btn-auth" onClick={onOpenAuth} title="Optional: sign in to save private case history">
            <LogIn size={14} />
            Sign In
          </button>
        )}
      </div>
    </header>
  );
}
