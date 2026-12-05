import { Cpu, EyeOff, FileWarning, KeyRound, Server, ShieldCheck } from "lucide-react";

const PILLARS = [
  {
    icon: KeyRound,
    title: "Local Secret & PII Redaction",
    desc: "Before any prompt leaves your machine or hits an LLM, CodeMedicAI scans for OpenAI/GitHub/AWS/Gemini/Stripe keys, JWTs, database URLs, private keys, and credential assignments—replacing them with deterministic placeholders and restoring them locally after repair.",
  },
  {
    icon: EyeOff,
    title: "Zero-Retention Confidential Mode",
    desc: "Enabled by default. Your source code, tracebacks, and repaired patches are processed strictly in memory and ephemeral temp directories—never written to SQLite, logs, or repair reports on disk.",
  },
  {
    icon: Server,
    title: "Ephemeral Sandbox + Stripped Env",
    desc: "Submitted code runs in a fresh, auto-deleted temp directory using Python isolated mode (-I) with a hard execution timeout and stripped environment variables—preventing access to server API keys or host configuration.",
  },
  {
    icon: FileWarning,
    title: "Pre-Execution AST Security Guard",
    desc: "Static AST inspection runs prior to both initial execution and every AI-generated repair attempt, blocking dangerous modules (subprocess, socket, ctypes, network clients) and reflection escapes.",
  },
  {
    icon: Cpu,
    title: "Local Zero-Egress LLM Option",
    desc: "Supports local Ollama models (e.g. Qwen 2.5 Coder) for 100% offline, zero-egress debugging, as well as cloud providers (Gemini, Groq, OpenAI) protected by automatic secret scrubbing.",
  },
  {
    icon: ShieldCheck,
    title: "Test-Driven & Minimal-Diff Validation",
    desc: "Repairs are never trusted blindly. The Validator Agent verifies syntax, runs optional user assertions inside the sandbox, and enforces code-preservation thresholds so logic isn't silently deleted.",
  },
];

export default function SecurityView({ health }) {
  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h2>Security &amp; Confidentiality Architecture</h2>
          <p>
            Designed so engineers can debug proprietary snippets with defense-in-depth
            privacy and isolation guarantees.
          </p>
        </div>
        {health && (
          <div className="pill pill-emerald">
            Active Mode: {health.llm?.privacy_label}
          </div>
        )}
      </div>

      <div className="security-grid">
        {PILLARS.map((p) => {
          const Icon = p.icon;
          return (
            <div key={p.title} className="security-card">
              <div className="security-icon">
                <Icon size={20} />
              </div>
              <h3>{p.title}</h3>
              <p>{p.desc}</p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
