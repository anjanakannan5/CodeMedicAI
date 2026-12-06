import { ArrowRight, CheckCircle2, EyeOff, KeyRound, Lock, Moon, Shield, Sun, Terminal } from "lucide-react";
import BrandLogo from "./BrandLogo";

const FEATURES = [
  {
    icon: KeyRound,
    title: "Automatic Secret Scrubbing",
    desc: "Masks API keys, tokens, passwords, and DB connection strings locally before prompts ever reach an AI model.",
  },
  {
    icon: Shield,
    title: "AST Guard & Isolated Sandbox",
    desc: "Blocks dangerous imports and executes untrusted snippets inside ephemeral temp directories with stripped host env vars.",
  },
  {
    icon: CheckCircle2,
    title: "Test-Driven Patch Validation",
    desc: "Every generated fix must pass Python syntax checks, diff-preservation limits, and your custom assert tests.",
  },
  {
    icon: EyeOff,
    title: "Zero-Retention Guest Mode",
    desc: "Debug sensitive code anonymously with zero DB persistence, or sign in to keep a private account-scoped history.",
  },
];

export default function LandingPage({
  theme,
  onToggleTheme,
  onGoAuth,
  onGoDashboard,
  user,
  backendOnline,
}) {
  return (
    <div className="landing-shell">
      <header className="landing-nav">
        <BrandLogo />
        <div className="landing-nav-actions">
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
            <button className="btn-coral" onClick={onGoDashboard}>
              Open Dashboard (@{user.username})
              <ArrowRight size={15} />
            </button>
          ) : (
            <>
              <button className="btn-secondary" onClick={onGoDashboard}>
                Continue as Guest
              </button>
              <button className="btn-coral" onClick={() => onGoAuth("login")}>
                Sign In / Create Account
                <ArrowRight size={15} />
              </button>
            </>
          )}
        </div>
      </header>

      <main className="landing-main">
        <section className="hero-grid">
          <div className="hero-copy">
            <div className="hero-badge">
              <Lock size={13} />
              <span>Zero-Retention Sandbox • Local Secret Redaction</span>
            </div>

            <h1>
              Debug, Explain, and Auto-Fix Python Code —{" "}
              <span className="hero-highlight">Safely.</span>
            </h1>

            <p className="hero-subtitle">
              Paste failing Python snippets and assertions. CodeMedic AI scans for unsafe
              operations, masks hardcoded credentials before AI calls, generates a minimal
              patch, and validates the fix inside an isolated sandbox.
            </p>

            <div className="hero-cta-row">
              {user ? (
                <button className="btn-coral btn-lg" onClick={onGoDashboard}>
                  <Terminal size={17} />
                  Go to Dashboard
                  <ArrowRight size={16} />
                </button>
              ) : (
                <>
                  <button className="btn-coral btn-lg" onClick={() => onGoAuth("register")}>
                    Get Started — Create Account
                    <ArrowRight size={16} />
                  </button>
                  <button className="btn-secondary btn-lg" onClick={() => onGoAuth("login")}>
                    Sign In
                  </button>
                  <button className="btn-ghost btn-lg" onClick={onGoDashboard}>
                    Try as Guest (Zero-Retention)
                  </button>
                </>
              )}
            </div>

            <div className="hero-status-line">
              <span className={`dot ${backendOnline ? "text-emerald" : "text-coral"}`} />
              <span>
                {backendOnline
                  ? "Backend API Online • Ready for sandbox execution"
                  : "Backend API Offline • Start python api.py to run live repairs"}
              </span>
            </div>
          </div>

          <div className="hero-preview-card">
            <div className="preview-header">
              <span className="preview-title">main.py — Live Auto-Patch Preview</span>
              <span className="preview-pill">1 Secret Masked • 2/2 Tests Passed</span>
            </div>
            <pre className="preview-code">
              <code>
                <span className="c-muted"># Hardcoded keys are masked before reaching LLM{"\n"}</span>
                <span>API_KEY = </span>
                <span className="c-emerald">&quot;__REDACTED_OPENAI_KEY_1__&quot;</span>
                {"\n\n"}
                <span>def calculate_average(numbers):{"\n"}</span>
                <span className="c-del">-   return sum(numbers) / len(numbers){"\n"}</span>
                <span className="c-add">+   return sum(numbers) / len(numbers) if numbers else 0{"\n"}</span>
                {"\n"}
                <span>assert calculate_average([]) == 0{"\n"}</span>
                <span className="c-emerald">✓ Verified in isolated sandbox (38 ms)</span>
              </code>
            </pre>
          </div>
        </section>

        <section className="features-grid">
          {FEATURES.map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="feature-card">
                <div className="feature-icon">
                  <Icon size={19} />
                </div>
                <h3>{f.title}</h3>
                <p>{f.desc}</p>
              </div>
            );
          })}
        </section>
      </main>
    </div>
  );
}
