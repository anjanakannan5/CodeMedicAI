import { Activity, BarChart3, Lock, ShieldCheck, Terminal } from "lucide-react";

export default function Header({ activeTab, setActiveTab, health, backendOnline }) {
  const zeroEgress = health?.llm?.zero_egress;
  const sandboxLabel =
    health?.sandbox_mode === "docker" ? "Docker Sandbox" : "Isolated Sandbox";

  return (
    <header className="topbar">
      <div className="topbar-left">
        <div className="brand">
          <div className="brand-icon">
            <ShieldCheck size={20} />
          </div>
          <div>
            <div className="brand-title">
              CodeMedic<span>AI</span>
            </div>
            <div className="brand-sub">Confidential Autonomous Repair</div>
          </div>
        </div>

        <nav className="nav-tabs" aria-label="Primary Navigation">
          <button
            className={`nav-tab ${activeTab === "debugger" ? "active" : ""}`}
            onClick={() => setActiveTab("debugger")}
          >
            <Terminal size={15} />
            Debugger
          </button>
          <button
            className={`nav-tab ${activeTab === "history" ? "active" : ""}`}
            onClick={() => setActiveTab("history")}
          >
            <BarChart3 size={15} />
            History &amp; Metrics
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
        <div className={`pill ${backendOnline ? "pill-emerald" : "pill-red"}`}>
          <span className="dot" />
          {backendOnline ? "API Connected" : "API Offline"}
        </div>

        {health && (
          <>
            <div className="pill pill-blue" title="Execution isolation mode">
              <Activity size={13} />
              {sandboxLabel}
            </div>
            <div
              className={`pill ${zeroEgress ? "pill-emerald" : "pill-amber"}`}
              title={health.llm?.privacy_label}
            >
              <Lock size={13} />
              {zeroEgress
                ? `Local LLM (${health.llm?.model})`
                : `${health.llm?.provider} + Redaction`}
            </div>
          </>
        )}
      </div>
    </header>
  );
}
