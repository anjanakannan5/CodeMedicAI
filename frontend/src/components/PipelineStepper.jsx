import { AlertTriangle, CheckCircle2, Circle, Loader2, RefreshCw } from "lucide-react";

const STAGES = [
  { id: "security_scan", label: "AST Security Check" },
  { id: "secret_redaction", label: "Secret Redaction" },
  { id: "execution", label: "Sandbox Execution" },
  { id: "analysis", label: "Traceback Analysis" },
  { id: "root_cause", label: "Root Cause AI" },
  { id: "repair", label: "Patch Generation" },
  { id: "validation", label: "Test Validation" },
];

function StageIcon({ status }) {
  if (status === "running") return <Loader2 size={15} className="spin text-coral" />;
  if (status === "done") return <CheckCircle2 size={15} className="text-emerald" />;
  if (status === "retry") return <RefreshCw size={15} className="text-amber" />;
  if (status === "failed") return <AlertTriangle size={15} className="text-coral" />;
  return <Circle size={15} className="text-muted" />;
}

export default function PipelineStepper({ stageMap, loading }) {
  const entries = Object.keys(stageMap || {});
  if (!loading && entries.length === 0) return null;

  return (
    <div className="stepper-card">
      <div className="stepper-header">
        <span>Agent Execution Pipeline</span>
        <span className="stepper-meta">
          {loading ? "Streaming live steps..." : "Pipeline complete"}
        </span>
      </div>
      <div className="stepper-grid">
        {STAGES.map((stage) => {
          const info = stageMap[stage.id];
          const status = info?.status || "pending";
          return (
            <div key={stage.id} className={`step-chip step-${status}`}>
              <StageIcon status={status} />
              <div className="step-info">
                <div className="step-title">{stage.label}</div>
                {info?.message && <div className="step-msg">{info.message}</div>}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
