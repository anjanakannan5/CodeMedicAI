import { useEffect, useState } from "react";
import Editor from "@monaco-editor/react";
import { ChevronDown, ChevronUp, FlaskConical, Lock, MessageSquarePlus } from "lucide-react";

import { fetchHealth, fetchMe, fetchSamples, setStoredToken, streamDiagnosis } from "./api";
import AuthPage from "./components/AuthPage";
import Header from "./components/Header";
import HistoryView from "./components/HistoryView";
import LandingPage from "./components/LandingPage";
import PipelineStepper from "./components/PipelineStepper";
import PrivacyBar from "./components/PrivacyBar";
import PulseMonitor from "./components/PulseMonitor";
import ResultsPanel from "./components/ResultsPanel";
import SecurityView from "./components/SecurityView";
import "./App.css";

const DEFAULT_CODE = `def calculate_average(numbers):
    total = sum(numbers)
    count = len(numbers)
    return total / count

data = []
result = calculate_average(data)
print("The average is:", result)`;

export default function App() {
  const [theme, setTheme] = useState(() => localStorage.getItem("codemedic_theme") || "light");
  const [page, setPage] = useState("launch"); // "launch" | "auth" | "dashboard"
  const [authInitialMode, setAuthInitialMode] = useState("login");
  const [activeTab, setActiveTab] = useState("debugger");

  const [health, setHealth] = useState(null);
  const [backendOnline, setBackendOnline] = useState(false);
  const [samples, setSamples] = useState([]);
  const [selectedSample, setSelectedSample] = useState("");

  const [user, setUser] = useState(null);

  const [code, setCode] = useState(DEFAULT_CODE);
  const [testCode, setTestCode] = useState("");
  const [userHint, setUserHint] = useState("");
  const [showAdvanced, setShowAdvanced] = useState(false);

  const [confidentialMode, setConfidentialMode] = useState(true);
  const [redactSecrets, setRedactSecrets] = useState(true);
  const [maxAttempts, setMaxAttempts] = useState(3);

  const [loading, setLoading] = useState(false);
  const [stageMap, setStageMap] = useState({});
  const [result, setResult] = useState(null);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("codemedic_theme", theme);
  }, [theme]);

  useEffect(() => {
    fetchHealth()
      .then((h) => {
        setHealth(h);
        setBackendOnline(true);
      })
      .catch(() => setBackendOnline(false));

    fetchSamples()
      .then((res) => setSamples(res.samples || []))
      .catch(() => {});

    fetchMe()
      .then((res) => {
        if (res.authenticated && res.user) {
          setUser(res.user);
        }
      })
      .catch(() => {});
  }, []);

  const toggleTheme = () => {
    setTheme((prev) => (prev === "dark" ? "light" : "dark"));
  };

  const openAuthPage = (mode = "login") => {
    setAuthInitialMode(mode);
    setPage("auth");
  };

  const handleToggleConfidential = (nextChecked) => {
    if (!nextChecked && !user) {
      openAuthPage("login");
      return;
    }
    setConfidentialMode(nextChecked);
  };

  const handleLogout = () => {
    setStoredToken("");
    setUser(null);
    setConfidentialMode(true);
  };

  const handleCodeChange = (val) => {
    const nextCode = val ?? "";
    setCode(nextCode);

    // Clear sample-attached tests/hints if user clears or replaces the sample code
    if (selectedSample) {
      const sample = samples.find((s) => s.id === selectedSample);
      if (sample && nextCode.trim() !== (sample.code || "").trim()) {
        setSelectedSample("");
        if (testCode === (sample.test_code || "")) setTestCode("");
        if (userHint === (sample.hint || "")) setUserHint("");
      }
    }
  };

  const handleSelectSample = (sampleId) => {
    setSelectedSample(sampleId);
    if (!sampleId) {
      setTestCode("");
      setUserHint("");
      return;
    }
    const found = samples.find((s) => s.id === sampleId);
    if (!found) return;
    setCode(found.code || "");
    setTestCode(found.test_code || "");
    setUserHint(found.hint || "");
    if (found.test_code || found.hint) setShowAdvanced(true);
    setResult(null);
    setStageMap({});
  };

  const handleDiagnose = async () => {
    setLoading(true);
    setResult(null);
    setStageMap({});

    try {
      const { result: finalRes } = await streamDiagnosis(
        {
          code,
          test_code: testCode,
          user_hint: userHint,
          confidential_mode: user ? confidentialMode : true,
          redact_secrets: redactSecrets,
          max_attempts: maxAttempts,
        },
        (ev) => {
          if (ev.stage && ev.stage !== "complete") {
            setStageMap((prev) => ({
              ...prev,
              [ev.stage]: { status: ev.status, message: ev.message },
            }));
          }
        }
      );
      setResult(finalRes);
      setBackendOnline(true);
    } catch (err) {
      setResult({
        status: "error",
        message: err.message || "Unable to connect to CodeMedic AI backend.",
      });
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setResult(null);
    setStageMap({});
  };

  const handleApplyFix = (repaired) => {
    setCode(repaired);
  };

  const handleLoadFromHistory = (savedCode) => {
    if (savedCode) {
      setCode(savedCode);
      setActiveTab("debugger");
      setResult(null);
      setStageMap({});
    }
  };

  if (page === "launch") {
    return (
      <LandingPage
        theme={theme}
        onToggleTheme={toggleTheme}
        onGoAuth={(mode) => openAuthPage(mode)}
        onGoDashboard={() => setPage("dashboard")}
        user={user}
        backendOnline={backendOnline}
      />
    );
  }

  if (page === "auth") {
    return (
      <AuthPage
        initialMode={authInitialMode}
        theme={theme}
        onToggleTheme={toggleTheme}
        onBack={() => setPage("launch")}
        onContinueGuest={() => {
          setConfidentialMode(true);
          setPage("dashboard");
        }}
        onAuthenticated={(u) => {
          setUser(u);
          setConfidentialMode(false);
          setPage("dashboard");
        }}
      />
    );
  }

  return (
    <div className="app-shell">
      <Header
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        health={health}
        backendOnline={backendOnline}
        user={user}
        onOpenAuth={() => openAuthPage("login")}
        onLogout={handleLogout}
        onGoHome={() => setPage("launch")}
        theme={theme}
        onToggleTheme={toggleTheme}
      />

      {activeTab === "debugger" && (
        <main className="workspace">
          <PulseMonitor loading={loading} result={result} />

          <PrivacyBar
            confidentialMode={user ? confidentialMode : true}
            onToggleConfidential={handleToggleConfidential}
            redactSecrets={redactSecrets}
            setRedactSecrets={setRedactSecrets}
            maxAttempts={maxAttempts}
            setMaxAttempts={setMaxAttempts}
            samples={samples}
            selectedSample={selectedSample}
            onSelectSample={handleSelectSample}
            onRun={handleDiagnose}
            onReset={handleReset}
            loading={loading}
            isAuthenticated={Boolean(user)}
          />

          <div className="split-grid">
            <section className="editor-pane">
              <div className="pane-header">
                <div className="pane-title">
                  <span className="lang-dot" />
                  <span>main.py</span>
                </div>
                <div className="pane-badges">
                  {(confidentialMode || !user) && (
                    <span className="micro-badge badge-emerald">
                      <Lock size={11} /> Zero-Retention
                    </span>
                  )}
                  <span className="micro-badge">{code.split("\n").length} lines</span>
                </div>
              </div>

              <div className="monaco-wrap">
                <Editor
                  height="380px"
                  defaultLanguage="python"
                  theme={theme === "dark" ? "vs-dark" : "vs"}
                  value={code}
                  onChange={handleCodeChange}
                  options={{
                    minimap: { enabled: false },
                    fontSize: 13.5,
                    lineNumbers: "on",
                    scrollBeyondLastLine: false,
                    automaticLayout: true,
                    padding: { top: 12, bottom: 12 },
                  }}
                />
              </div>

              <div className="advanced-drawer">
                <button
                  type="button"
                  className="drawer-toggle"
                  onClick={() => setShowAdvanced(!showAdvanced)}
                >
                  <span>
                    <FlaskConical size={14} /> Validation Tests &amp; Repair Hint (Optional)
                    {(testCode.trim() || userHint.trim()) && (
                      <span className="micro-badge badge-emerald">Active</span>
                    )}
                  </span>
                  {showAdvanced ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
                </button>

                {showAdvanced && (
                  <div className="drawer-body">
                    <div className="field-group">
                      <div className="field-label-row">
                        <label htmlFor="hint-input">
                          <MessageSquarePlus size={13} /> Repair Constraint / Hint
                        </label>
                        {(testCode.trim() || userHint.trim()) && (
                          <button
                            type="button"
                            className="btn-xs"
                            onClick={() => {
                              setTestCode("");
                              setUserHint("");
                            }}
                          >
                            Clear tests &amp; hint
                          </button>
                        )}
                      </div>
                      <input
                        id="hint-input"
                        type="text"
                        value={userHint}
                        onChange={(e) => setUserHint(e.target.value)}
                        placeholder="e.g., Return 0 on empty input, or raise ValueError..."
                      />
                    </div>

                    <div className="field-group">
                      <label htmlFor="test-code-area">
                        <FlaskConical size={13} /> Python Assertions (Must Pass After Fix)
                      </label>
                      <textarea
                        id="test-code-area"
                        rows={3}
                        value={testCode}
                        onChange={(e) => setTestCode(e.target.value)}
                        placeholder="assert my_func(10) == 20"
                        spellCheck="false"
                      />
                    </div>
                  </div>
                )}
              </div>
            </section>

            <section className="output-pane">
              <PipelineStepper stageMap={stageMap} loading={loading} />
              <ResultsPanel
                originalCode={code}
                result={result}
                onApplyFix={handleApplyFix}
                theme={theme}
              />
            </section>
          </div>
        </main>
      )}

      {activeTab === "history" && (
        <HistoryView
          onLoadIntoEditor={handleLoadFromHistory}
          user={user}
          onOpenAuth={() => openAuthPage("login")}
        />
      )}

      {activeTab === "security" && <SecurityView health={health} />}
    </div>
  );
}
