import { EyeOff, FileCode2, KeyRound, Play, RotateCcw } from "lucide-react";

export default function PrivacyBar({
  confidentialMode,
  onToggleConfidential,
  redactSecrets,
  setRedactSecrets,
  maxAttempts,
  setMaxAttempts,
  samples,
  selectedSample,
  onSelectSample,
  onRun,
  onReset,
  loading,
  isAuthenticated,
}) {
  return (
    <div className="control-bar">
      <div className="control-group">
        <label
          className="toggle-card"
          title={
            isAuthenticated
              ? "When enabled, your code and tracebacks are never saved to the database."
              : "Guest mode enforces Zero-Retention automatically. Sign in to save private run history."
          }
        >
          <input
            type="checkbox"
            checked={confidentialMode}
            onChange={(e) => onToggleConfidential(e.target.checked)}
          />
          <span className="toggle-ui" />
          <span className="toggle-text">
            <EyeOff size={14} />
            <span>
              <strong>Zero-Retention</strong>
              <small>
                {confidentialMode
                  ? isAuthenticated
                    ? "No storage (ephemeral)"
                    : "Guest locked ON"
                  : "Saving to my account"}
              </small>
            </span>
          </span>
        </label>

        <label
          className="toggle-card"
          title="Masks API keys, tokens, passwords, and DB URLs before sending code to the AI model."
        >
          <input
            type="checkbox"
            checked={redactSecrets}
            onChange={(e) => setRedactSecrets(e.target.checked)}
          />
          <span className="toggle-ui" />
          <span className="toggle-text">
            <KeyRound size={14} />
            <span>
              <strong>Secret Scrubber</strong>
              <small>{redactSecrets ? "Auto-mask credentials" : "Redaction off"}</small>
            </span>
          </span>
        </label>
      </div>

      <div className="control-group">
        <div className="select-wrap">
          <FileCode2 size={14} />
          <select
            aria-label="Load sample bug"
            value={selectedSample}
            onChange={(e) => onSelectSample(e.target.value)}
          >
            <option value="">Sample Bugs...</option>
            {samples.map((s) => (
              <option key={s.id} value={s.id}>
                {s.title}
              </option>
            ))}
          </select>
        </div>

        <div className="select-wrap" title="Maximum autonomous repair attempts">
          <span className="select-label">Retries:</span>
          <select
            aria-label="Max repair attempts"
            value={maxAttempts}
            onChange={(e) => setMaxAttempts(Number(e.target.value))}
          >
            <option value={1}>1</option>
            <option value={2}>2</option>
            <option value={3}>3</option>
          </select>
        </div>

        <button className="btn-secondary" onClick={onReset} disabled={loading} title="Clear output">
          <RotateCcw size={14} />
          Clear
        </button>

        <button className="btn-coral" onClick={onRun} disabled={loading}>
          <Play size={15} />
          {loading ? "Running Pipeline..." : "Debug & Auto-Fix"}
        </button>
      </div>
    </div>
  );
}
