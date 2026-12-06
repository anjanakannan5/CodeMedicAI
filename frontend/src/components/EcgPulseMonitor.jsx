import { Activity } from "lucide-react";

export default function EcgPulseMonitor({ loading, result }) {
  let state = "standby";
  let statusLabel = "STANDBY • NORMAL SINUS";
  let bpm = "72 BPM";

  if (loading) {
    state = "scanning";
    statusLabel = "TRIAGE ACTIVE • SCANNING CODE";
    bpm = "118 BPM";
  } else if (result?.status === "blocked") {
    state = "critical";
    statusLabel = "QUARANTINED • POLICY BLOCK";
    bpm = "ALERT";
  } else if (result?.status === "error") {
    state = "critical";
    statusLabel = "SIGNAL LOST • OFFLINE";
    bpm = "---";
  } else if (result?.status === "success") {
    state = "healthy";
    statusLabel = "HEALTHY • ZERO DEFECTS";
    bpm = "68 BPM";
  } else if (result?.status === "failed" && result?.repaired) {
    state = "healthy";
    statusLabel = "REPAIRED • VITALS STABILIZED";
    bpm = "70 BPM";
  } else if (result?.status === "failed" && !result?.repaired) {
    state = "critical";
    statusLabel = "CRITICAL • UNRESOLVED FAULT";
    bpm = "142 BPM";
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
        <span className="ecg-bpm">{bpm}</span>
      </div>
    </div>
  );
}
