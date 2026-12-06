import { useState } from "react";
import { ArrowLeft, EyeOff, Moon, ShieldCheck, Sun } from "lucide-react";
import { loginUser, registerUser } from "../api";
import BrandLogo from "./BrandLogo";

export default function AuthPage({
  initialMode = "login",
  theme,
  onToggleTheme,
  onBack,
  onContinueGuest,
  onAuthenticated,
}) {
  const [mode, setMode] = useState(initialMode);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const fn = mode === "login" ? loginUser : registerUser;
      const res = await fn(username, password);
      onAuthenticated(res.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-shell">
      <header className="landing-nav">
        <button className="btn-secondary" onClick={onBack}>
          <ArrowLeft size={15} />
          Back to Home
        </button>

        <button
          type="button"
          className="theme-btn"
          onClick={onToggleTheme}
          aria-label="Toggle Light/Dark theme"
          title={theme === "dark" ? "Switch to Light mode" : "Switch to Dark mode"}
        >
          {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
        </button>
      </header>

      <main className="auth-main">
        <div className="auth-card">
          <div className="auth-brand-row">
            <BrandLogo
              size={40}
              subtitle="Sign in to save private run history, or continue as guest"
            />
          </div>

          <div className="modal-tabs">
            <button
              type="button"
              className={mode === "login" ? "active" : ""}
              onClick={() => {
                setMode("login");
                setError("");
              }}
            >
              Sign In
            </button>
            <button
              type="button"
              className={mode === "register" ? "active" : ""}
              onClick={() => {
                setMode("register");
                setError("");
              }}
            >
              Create Account
            </button>
          </div>

          <form onSubmit={handleSubmit} className="modal-form">
            <div className="field-group">
              <label htmlFor="auth-username">Username or Email</label>
              <input
                id="auth-username"
                type="text"
                required
                minLength={3}
                maxLength={120}
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="you@example.com or dev_handle"
                autoComplete="username"
              />
            </div>

            <div className="field-group">
              <label htmlFor="auth-password">Password (min 8 characters)</label>
              <input
                id="auth-password"
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                autoComplete={mode === "login" ? "current-password" : "new-password"}
              />
            </div>

            {error && <div className="modal-error">{error}</div>}

            <button type="submit" className="btn-coral modal-submit" disabled={submitting}>
              <ShieldCheck size={15} />
              {submitting
                ? "Authenticating..."
                : mode === "login"
                ? "Sign In & Open Dashboard"
                : "Create Account & Open Dashboard"}
            </button>
          </form>

          <div className="auth-divider">
            <span>or</span>
          </div>

          <div className="auth-guest-box">
            <button type="button" className="btn-secondary modal-submit" onClick={onContinueGuest}>
              <EyeOff size={15} />
              Continue as Guest (Zero-Retention Mode)
            </button>
            <p>
              Guest sessions process code purely in memory and never persist snippets to the database.
            </p>
          </div>
        </div>
      </main>
    </div>
  );
}
