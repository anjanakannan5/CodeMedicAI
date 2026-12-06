import { Cpu, EyeOff, FileWarning, KeyRound, Server, ShieldCheck, UserCheck } from "lucide-react";

const PILLARS = [
  {
    icon: KeyRound,
    title: "Local Credential & PII Scrubber",
    desc: "Before any prompt reaches an AI model, CodeMedic AI masks API keys (OpenAI, GitHub, AWS, Google, Slack, Stripe), JWTs, database URLs, private keys, emails, and secret assignments—restoring them locally only in the final patch.",
  },
  {
    icon: EyeOff,
    title: "Zero-Retention Guest Default",
    desc: "Anyone can triage code anonymously with zero sign-up. Guest sessions enforce Zero-Retention on the server so source code and tracebacks are processed solely in ephemeral memory and never persisted.",
  },
  {
    icon: UserCheck,
    title: "Optional Private Case Vault",
    desc: "Signed-in engineers can optionally archive past repairs in an account-isolated vault backed by PBKDF2 password hashing and signed tokens—so no user can ever access another user's code.",
  },
  {
    icon: Server,
    title: "Quarantined Execution + Stripped Env",
    desc: "Untrusted code executes inside a fresh, auto-deleted temp directory using Python isolated mode (-I) with hard timeouts and stripped environment variables—preventing access to server keys or host files.",
  },
  {
    icon: FileWarning,
    title: "AST Containment Policy",
    desc: "Static AST inspection checks both submitted snippets and AI-generated patches before execution, blocking dangerous modules (subprocess, socket, ctypes, network clients) and reflection escapes.",
  },
  {
    icon: Cpu,
    title: "Zero-Egress Local AI or Scrubbed Cloud",
    desc: "Run 100% locally via Ollama for zero external network egress, or deploy with cloud models (Gemini, Groq, OpenAI) protected by automatic secret scrubbing and minimal-diff validation.",
  },
];

export default function SecurityView({ health }) {
  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h2>Sterile Sandbox &amp; Confidentiality Protocol</h2>
          <p>
            Defense-in-depth clinical isolation designed so developers can safely diagnose
            proprietary code without leaking secrets or exposing host infrastructure.
          </p>
        </div>
        {health && (
          <div className="pill pill-emerald">
            <ShieldCheck size={14} />
            Active: {health.llm?.privacy_label}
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
