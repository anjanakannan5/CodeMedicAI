import { useState } from "react";
import { Lock, ShieldCheck, X } from "lucide-react";
import { loginUser, registerUser } from "../api";

export default function AuthModal({ isOpen, onClose, onAuthenticated }) {
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const fn = mode === "login" ? loginUser : registerUser;
      const res = await fn(username, password);
      onAuthenticated(res.user);
      setUsername("");
      setPassword("");
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Account Access">
      <div className="modal-card">
        <div className="modal-header">
          <div className="modal-title-wrap">
            <div className="modal-badge">
              <Lock size={16} />
            </div>
            <div>
              <h3>{mode === "login" ? "Sign In to Case Vault" : "Create Private Vault"}</h3>
              <p>Optional — Guest mode always runs with Zero-Retention.</p>
            </div>
          </div>
          <button className="icon-close" onClick={onClose} aria-label="Close modal">
            <X size={18} />
          </button>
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
            <label htmlFor="auth-username">Username</label>
            <input
              id="auth-username"
              type="text"
              required
              minLength={3}
              maxLength={32}
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="e.g., anjana_dev"
              autoComplete="username"
            />
          </div>

          <div className="field-group">
            <label htmlFor="auth-password">Password (min 8 chars)</label>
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

          <button type="submit" className="btn-primary modal-submit" disabled={submitting}>
            <ShieldCheck size={15} />
            {submitting
              ? "Securing Vault..."
              : mode === "login"
              ? "Sign In"
              : "Create Private Account"}
          </button>
        </form>
      </div>
    </div>
  );
}
