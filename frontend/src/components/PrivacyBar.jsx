import { EyeOff, FileCode2, KeyRound, Play, RotateCcw } from "lucide-react";

export default function PrivacyBar({
  confidentialMode,
  setConfidentialMode,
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
}) {
  return (
    <div className="control-bar">
      <div className="control-group">
        <label className="toggle-card" title="When enabled, your code and errors are never saved to disk or database.">
          <input
            type="checkbox"
            checked={confidentialMode}
            onChange={(e) => setConfidentialMode(e.target.checked)}
          />
          <span className="toggle-ui" />
          <span className="toggle-text">
            <EyeOff size={14} />
            <span>
              <strong>Zero-Retention</strong>
              <small>{confidentialMode ? "No DB/disk storage" : "Saving to History"}</small>
            </span>
          </span>
        </label>

        <label className="toggle-card" title="Masks API keys, tokens, passwords, and DB URLs before sending code to the AI model.">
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
            <option value="">Load Sample Bug...</option>
            {samples.map((s) => (
              <option key={s.id} value={s.id}>
                {s.title}
              </option>
            ))}
          </select>
        </div>

        <div className="select-wrap" title="Maximum autonomous repair iterations">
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
          Reset
        </button>

        <button className="btn-primary" onClick={onRun} disabled={loading}>
          <Play size={15} />
          {loading ? "Running Pipeline..." : "Diagnose & Repair"}
        </button>
      </div>
    </div>
  );
}
