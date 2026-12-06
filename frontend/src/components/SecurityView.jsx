import { Cpu, EyeOff, FileWarning, KeyRound, Server, ShieldCheck, UserCheck } from "lucide-react";

const PILLARS = [
  {
    icon: KeyRound,
    title: "Local Secret & PII Redaction",
    desc: "Before any prompt reaches an AI model, CodeMedic AI masks API keys (OpenAI, GitHub, AWS, Google, Slack, Stripe), JWTs, database URLs, private keys, emails, and credential assignments—restoring them locally only in the final diff.",
  },
  {
    icon: EyeOff,
    title: "Zero-Retention Guest Default",
    desc: "Anyone can debug code anonymously with zero login. Guest sessions enforce Zero-Retention on the server so source code and tracebacks remain strictly in ephemeral memory and are never persisted.",
  },
  {
    icon: UserCheck,
    title: "Account-Isolated Run History",
    desc: "Signed-in users can optionally disable Zero-Retention to save past fixes in an account-scoped history protected by PBKDF2 password hashing and HMAC-signed bearer tokens.",
  },
  {
    icon: Server,
    title: "Isolated Sandbox + Stripped Env",
    desc: "Submitted Python code executes inside a fresh, auto-deleted temp directory using Python isolated mode (-I) with hard timeouts and stripped environment variables—preventing access to host secrets or files.",
  },
  {
    icon: FileWarning,
    title: "Pre-Execution AST Security Guard",
    desc: "Static AST inspection checks both submitted code and LLM-generated patches before execution, blocking dangerous modules (subprocess, socket, ctypes, network clients) and reflection escapes.",
  },
  {
    icon: Cpu,
    title: "Local Zero-Egress AI or Scrubbed Cloud",
    desc: "Run 100% locally via Ollama for zero external network egress, or deploy with cloud models (Gemini, Groq, OpenAI) protected by automatic secret scrubbing and diff-preservation checks.",
  },
];

export default function SecurityView({ health }) {
  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h2>Security &amp; Confidentiality Architecture</h2>
          <p>
            Defense-in-depth engineering designed so developers can safely debug proprietary
            snippets without leaking secrets or exposing server infrastructure.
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
