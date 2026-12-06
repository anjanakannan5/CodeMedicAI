import { Activity } from "lucide-react";

export default function PulseMonitor({ loading, result }) {
  let state = "standby";
  let statusLabel = "READY • SANDBOX IDLE";
  let metric = "IDLE";

  if (loading) {
    state = "scanning";
    statusLabel = "RUNNING • ANALYZING & PATCHING";
    metric = "LIVE";
  } else if (result?.status === "blocked") {
    state = "critical";
    statusLabel = "BLOCKED • SECURITY POLICY VIOLATION";
    metric = "DENIED";
  } else if (result?.status === "error") {
    state = "critical";
    statusLabel = "ERROR • BACKEND UNREACHABLE";
    metric = "OFFLINE";
  } else if (result?.status === "success") {
    state = "healthy";
    statusLabel = "PASSED • ZERO ERRORS FOUND";
    metric = `${result.duration_ms ?? 0} ms`;
  } else if (result?.status === "failed" && result?.repaired) {
    state = "healthy";
    statusLabel = "FIXED • PATCH VALIDATED";
    metric = `${result.duration_ms ?? 0} ms`;
  } else if (result?.status === "failed" && !result?.repaired) {
    state = "critical";
    statusLabel = "FAILED • COULD NOT AUTO-REPAIR";
    metric = `${result.duration_ms ?? 0} ms`;
  }

  return (
    <div className={`ecg-strip ecg-${state}`}>
      <div className="ecg-left">
        <Activity size={15} className="ecg-icon" />
        <span className="ecg-status">{statusLabel}</span>
      </div>

      <div className="ecg-wave-box" aria-hidden="true">
        <svg viewBox="0 0 420 44" preserveAspectRatio="none" className="ecg-svg">
          <path
            className="ecg-grid-line"
            d="M0 22 H420"
            stroke="rgba(255,255,255,0.08)"
            strokeWidth="1"
          />
          <path
            className="ecg-wave-path"
            d="M0 22 L48 22 L56 17 L64 22 L78 22 L84 6 L92 38 L100 12 L106 22 L145 22 L153 17 L161 22 L175 22 L181 6 L189 38 L197 12 L203 22 L245 22 L253 17 L261 22 L275 22 L281 6 L289 38 L297 12 L303 22 L345 22 L353 17 L361 22 L375 22 L381 6 L389 38 L397 12 L403 22 L420 22"
            fill="none"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </div>

      <div className="ecg-right">
        <span className="ecg-bpm">{metric}</span>
      </div>
    </div>
  );
}
