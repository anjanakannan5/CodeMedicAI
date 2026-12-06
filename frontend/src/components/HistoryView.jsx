import { useEffect, useState } from "react";
import { ArrowUpRight, Lock, LogIn, RefreshCw, Trash2 } from "lucide-react";
import { clearHistory, fetchHistory, fetchStats } from "../api";

export default function HistoryView({ onLoadIntoEditor, user, onOpenAuth }) {
  const [stats, setStats] = useState(null);
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [s, h] = await Promise.all([fetchStats(), fetchHistory(30)]);
      setStats(s);
      setItems(h.items || []);
    } catch {
      // ignore offline
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let active = true;
    Promise.all([fetchStats(), fetchHistory(30)])
      .then(([s, h]) => {
        if (!active) return;
        setStats(s);
        setItems(h.items || []);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [user]);

  const handleClear = async () => {
    await clearHistory();
    await loadAll();
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h2>Run History &amp; Metrics</h2>
          <p>
            Aggregate metrics only count exception types and pass rates. Saved code history is
            strictly isolated per signed-in user—guest runs are never stored.
          </p>
        </div>
        <div className="page-actions">
          <button className="btn-secondary" onClick={loadAll} disabled={loading}>
            <RefreshCw size={14} />
            Refresh
          </button>
          {user && (
            <button className="btn-danger" onClick={handleClear} disabled={items.length === 0}>
              <Trash2 size={14} />
              Clear My History
            </button>
          )}
        </div>
      </div>

      {stats && (
        <div className="metrics-grid">
          <div className="metric-card">
            <span className="metric-label">Total Runs</span>
            <span className="metric-value">{stats.total_runs}</span>
          </div>
          <div className="metric-card">
            <span className="metric-label">Fix Success Rate</span>
            <span className="metric-value text-emerald">{stats.success_rate}%</span>
          </div>
          <div className="metric-card">
            <span className="metric-label">Avg Pipeline Latency</span>
            <span className="metric-value">{stats.avg_duration_ms} ms</span>
          </div>
          <div className="metric-card">
            <span className="metric-label">Zero-Retention Runs</span>
            <span className="metric-value text-coral">{stats.confidential_runs}</span>
          </div>
        </div>
      )}

      {stats?.breakdown?.length > 0 && (
        <div className="panel-card padded-card">
          <div className="section-label">Exception Frequency (Anonymous Counters)</div>
          <div className="breakdown-list">
            {stats.breakdown.map((row) => {
              const pct = stats.total_runs ? Math.round((row.count / stats.total_runs) * 100) : 0;
              return (
                <div key={row.exception_type} className="breakdown-row">
                  <span className="breakdown-name">{row.exception_type || "None"}</span>
                  <div className="breakdown-bar-bg">
                    <div className="breakdown-bar-fill" style={{ width: `${pct}%` }} />
                  </div>
                  <span className="breakdown-count">
                    {row.count} ({row.repaired_count} fixed)
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      <div className="panel-card padded-card">
        <div className="section-label">
          Saved Run History {user ? `(${user.username})` : "(Sign In Optional)"}
        </div>

        {!user ? (
          <div className="vault-locked">
            <div className="vault-lock-icon">
              <Lock size={20} />
            </div>
            <div>
              <strong>Guest Confidentiality Enforced</strong>
              <p>
                In Guest mode, CodeMedic AI never writes your code to a shared database. Sign in
                to unlock private, account-isolated history when you turn Zero-Retention off.
              </p>
            </div>
            <button className="btn-coral" onClick={onOpenAuth}>
              <LogIn size={14} />
              Sign In / Create Account
            </button>
          </div>
        ) : items.length === 0 ? (
          <div className="empty-history">
            No saved runs yet. Toggle <strong>Zero-Retention</strong> off on the Code Debugger
            tab to save future runs under <strong>{user.username}</strong>.
          </div>
        ) : (
          <div className="history-list">
            {items.map((item) => (
              <div key={item.id} className="history-item">
                <div className="history-main">
                  <div className="history-top">
                    <span className={`badge ${item.repaired ? "badge-emerald" : "badge-coral"}`}>
                      {item.repaired ? "FIXED" : "FAILED"}
                    </span>
                    <strong>{item.exception_type}</strong>
                    <span className="history-msg">{item.error_message}</span>
                  </div>
                  <div className="history-meta">
                    <span>{item.timestamp}</span>
                    <span>Line {item.line_number || "?"}</span>
                    <span>{item.attempts_used} attempt(s)</span>
                    <span>{item.duration_ms} ms</span>
                  </div>
                </div>
                <button
                  className="btn-xs"
                  onClick={() => onLoadIntoEditor(item.full_source_code)}
                >
                  <ArrowUpRight size={13} />
                  Load in Editor
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
