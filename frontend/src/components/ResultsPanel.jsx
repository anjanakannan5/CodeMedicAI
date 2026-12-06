import { useState } from "react";
import { DiffEditor } from "@monaco-editor/react";
import {
  AlertOctagon,
  Check,
  CheckCircle2,
  Copy,
  Download,
  FileCheck2,
  FileDiff,
  Lock,
  ShieldAlert,
  Sparkles,
  Terminal,
} from "lucide-react";

export default function ResultsPanel({ originalCode, result, onApplyFix, theme }) {
  const [activeTab, setActiveTab] = useState("diff");
  const [copied, setCopied] = useState(false);

  if (!result) {
    return (
      <div className="empty-results">
        <div className="empty-icon">
          <Terminal size={24} />
        </div>
        <h3>Ready to Debug Your Python Code</h3>
        <p>
          Paste your snippet on the left or pick a sample bug above. CodeMedic AI runs static
          AST checks, masks secrets locally, executes in an isolated sandbox, and validates
          any generated fix against your tests.
        </p>
        <div className="empty-pills">
          <span>Zero-Retention Default</span>
          <span>Local Secret Scrubbing</span>
          <span>AST Security Policy</span>
          <span>Assertion Verified</span>
        </div>
      </div>
    );
  }

  if (result.status === "blocked" || result.status === "error") {
    return (
      <div className="panel-card alert-panel">
        <div className="alert-title">
          <ShieldAlert size={20} className="text-coral" />
          <span>
            {result.status === "blocked"
              ? "Blocked by Sandbox Security Policy"
              : "Backend Connection Error"}
          </span>
        </div>
        <p className="alert-desc">{result.message}</p>
        {result.security_violations?.length > 0 && (
          <ul className="violation-list">
            {result.security_violations.map((v, idx) => (
              <li key={idx}>{v}</li>
            ))}
          </ul>
        )}
      </div>
    );
  }

  if (result.status === "success") {
    return (
      <div className="panel-card">
        <div className="result-banner banner-success">
          <CheckCircle2 size={18} />
          <div className="banner-text">
            <strong>Program Passed — Zero Errors Detected</strong>
            <span>Executed cleanly with all assertions passing ({result.duration_ms} ms)</span>
          </div>
        </div>
        <div className="section-block padded-block">
          <div className="section-label">Standard Output</div>
          <pre className="code-output">{result.output || "(no stdout output)"}</pre>
        </div>
        <div className="padded-block-bottom">{renderPrivacySection(result.privacy_report)}</div>
      </div>
    );
  }

  const repairedCode = result.repaired_code || "";
  const effectiveTab =
    activeTab === "diff" && !result.repaired ? "root_cause" : activeTab;

  const handleCopy = async () => {
    if (!repairedCode) return;
    await navigator.clipboard.writeText(repairedCode);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const downloadFile = (content, filename) => {
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const exportMarkdownReport = () => {
    const md = [
      "# CodeMedic AI — Debug & Patch Report",
      "",
      `- **Status:** ${result.repaired ? "FIXED & VALIDATED" : "UNRESOLVED"}`,
      `- **Exception:** \`${result.error_type}\` at line \`${result.line_number || "?"}\``,
      `- **Message:** ${result.error_message}`,
      `- **Attempts Used:** ${result.attempts_used}`,
      `- **Diff Similarity:** ${Math.round((result.similarity || 0) * 100)}%`,
      `- **Zero-Retention:** ${result.confidential_mode ? "ON" : "OFF (Saved to Account)"}`,
      `- **Secrets Masked:** ${result.privacy_report?.secrets_redacted || 0}`,
      "",
      "## Root Cause Analysis",
      result.root_cause || "N/A",
      "",
      "## Patched Code",
      "```python",
      repairedCode || "# No patched code generated",
      "```",
      "",
      "## Verified Output",
      "```text",
      result.output || "(none)",
      "```",
    ].join("\n");
    downloadFile(md, "codemedic_report.md");
  };

  return (
    <div className="panel-card">
      <div className={`result-banner ${result.repaired ? "banner-success" : "banner-failed"}`}>
        {result.repaired ? <CheckCircle2 size={18} /> : <AlertOctagon size={18} />}
        <div className="banner-text">
          <strong>
            {result.repaired
              ? `Fixed & Validated in ${result.attempts_used} attempt(s)`
              : "Automatic Repair Unsuccessful"}
          </strong>
          <span>
            {result.error_type}: {result.error_message}
            {result.line_number ? ` (Line ${result.line_number})` : ""}
          </span>
        </div>
        <div className="banner-badges">
          {result.similarity > 0 && (
            <span className="mini-badge" title="Code preservation similarity">
              {Math.round(result.similarity * 100)}% preserved
            </span>
          )}
          <span className="mini-badge">{result.duration_ms} ms</span>
        </div>
      </div>

      <div className="result-tabs-bar">
        <div className="result-tabs">
          {result.repaired && (
            <button
              className={`sub-tab ${effectiveTab === "diff" ? "active" : ""}`}
              onClick={() => setActiveTab("diff")}
            >
              <FileDiff size={14} />
              Diff View
            </button>
          )}
          <button
            className={`sub-tab ${effectiveTab === "root_cause" ? "active" : ""}`}
            onClick={() => setActiveTab("root_cause")}
          >
            <Sparkles size={14} />
            Root Cause
          </button>
          <button
            className={`sub-tab ${effectiveTab === "execution" ? "active" : ""}`}
            onClick={() => setActiveTab("execution")}
          >
            <Terminal size={14} />
            Execution &amp; Attempts
          </button>
          <button
            className={`sub-tab ${effectiveTab === "privacy" ? "active" : ""}`}
            onClick={() => setActiveTab("privacy")}
          >
            <Lock size={14} />
            Privacy Audit
            {result.privacy_report?.secrets_redacted > 0 && (
              <span className="count-pill">{result.privacy_report.secrets_redacted}</span>
            )}
          </button>
        </div>

        <div className="result-actions">
          {result.repaired && (
            <>
              <button className="btn-xs btn-xs-emerald" onClick={() => onApplyFix(repairedCode)}>
                <FileCheck2 size={13} />
                Apply Fix
              </button>
              <button className="btn-xs" onClick={handleCopy}>
                {copied ? <Check size={13} /> : <Copy size={13} />}
                {copied ? "Copied" : "Copy"}
              </button>
              <button
                className="btn-xs"
                onClick={() => downloadFile(repairedCode, "fixed_code.py")}
              >
                <Download size={13} />
                .py
              </button>
              {result.diff && (
                <button
                  className="btn-xs"
                  onClick={() => downloadFile(result.diff, "fix.patch")}
                >
                  <Download size={13} />
                  .patch
                </button>
              )}
            </>
          )}
          <button className="btn-xs" onClick={exportMarkdownReport}>
            <Download size={13} />
            Report
          </button>
        </div>
      </div>

      <div className="result-body">
        {effectiveTab === "diff" && result.repaired && (
          <div className="diff-wrapper">
            <DiffEditor
              height="360px"
              language="python"
              theme={theme === "dark" ? "vs-dark" : "vs"}
              original={originalCode}
              modified={repairedCode}
              options={{
                readOnly: true,
                renderSideBySide: true,
                minimap: { enabled: false },
                fontSize: 13,
                scrollBeyondLastLine: false,
                automaticLayout: true,
              }}
            />
          </div>
        )}

        {effectiveTab === "root_cause" && (
          <div className="section-stack">
            <div className="section-block">
              <div className="section-label">Root Cause &amp; Explanation</div>
              <div className="prose-box">{result.root_cause || "No explanation available."}</div>
            </div>
            {result.traceback && (
              <div className="section-block">
                <div className="section-label">Original Traceback</div>
                <pre className="code-output traceback">{result.traceback}</pre>
              </div>
            )}
          </div>
        )}

        {effectiveTab === "execution" && (
          <div className="section-stack">
            <div className="section-block">
              <div className="section-label">Verified Program Output</div>
              <pre className="code-output">
                {result.output ||
                  (result.repaired ? "(clean exit, no stdout)" : result.validation_reason)}
              </pre>
            </div>
            {result.attempts_history?.length > 0 && (
              <div className="section-block">
                <div className="section-label">Repair Loop Attempts</div>
                <div className="attempts-list">
                  {result.attempts_history.map((att) => (
                    <div key={att.attempt} className="attempt-row">
                      <span className={`badge ${att.valid ? "badge-emerald" : "badge-coral"}`}>
                        Attempt #{att.attempt} — {att.valid ? "PASSED" : "REJECTED"}
                      </span>
                      <span className="attempt-reason">{att.reason}</span>
                      <span className="attempt-meta">{att.duration_ms} ms</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {effectiveTab === "privacy" && renderPrivacySection(result.privacy_report)}
      </div>
    </div>
  );
}

function renderPrivacySection(privacy) {
  if (!privacy) return null;
  return (
    <div className="section-stack">
      <div className="privacy-grid">
        <div className="privacy-stat">
          <span className="stat-k">Zero-Retention Mode</span>
          <span className={`stat-v ${privacy.zero_retention ? "text-emerald" : "text-amber"}`}>
            {privacy.zero_retention ? "Active (Nothing Stored)" : "Saved to Your Account"}
          </span>
        </div>
        <div className="privacy-stat">
          <span className="stat-k">Secrets Masked Before AI</span>
          <span className="stat-v">{privacy.secrets_redacted}</span>
        </div>
        <div className="privacy-stat">
          <span className="stat-k">Sandbox Mode</span>
          <span className="stat-v">{privacy.sandbox_mode}</span>
        </div>
        <div className="privacy-stat">
          <span className="stat-k">LLM Data Egress</span>
          <span className="stat-v">{privacy.llm?.privacy_label}</span>
        </div>
      </div>

      {privacy.findings?.length > 0 && (
        <div className="section-block">
          <div className="section-label">Redacted Secrets (Restored Locally Only)</div>
          <div className="attempts-list">
            {privacy.findings.map((f, idx) => (
              <div key={idx} className="attempt-row">
                <span className="badge badge-emerald">{f.type}</span>
                <code>{f.placeholder}</code>
                <span className="attempt-meta">{f.masked_preview}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
