import { useState } from "react";
import "./App.css";

function App() {
  const [code, setCode] = useState(`def calculate_average(numbers):
    total = sum(numbers)
    count = len(numbers)
    return total / count

data = []

result = calculate_average(data)

print("The average is:", result)`);

  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const handleDiagnose = async () => {
    setLoading(true);
    setResult(null);

    try {
      const response = await fetch("http://127.0.0.1:5000/diagnose", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          code: code,
        }),
      });

      const data = await response.json();

      setResult(data);
    } catch (error) {
      console.error(error);

      setResult({
        status: "error",
        message: "Unable to connect to CodeMedic AI backend.",
      });
    }

    setLoading(false);
  };

  return (
    <div className="app">
      <h1>CodeMedic AI</h1>

      <p className="subtitle">
        Autonomous AI-Powered Code Repair & Validation System
      </p>

      <div className="editor-container">
        <div className="editor-header">
          <span>Python Code</span>

          <span className="status">
            {loading ? "Analyzing..." : "Ready"}
          </span>
        </div>

        <textarea
          value={code}
          onChange={(e) => setCode(e.target.value)}
          placeholder="Paste your Python code here..."
          spellCheck="false"
        />
      </div>

      <button
        className="diagnose-btn"
        onClick={handleDiagnose}
        disabled={loading}
      >
        {loading ? "Analyzing..." : "Diagnose & Repair"}
      </button>

      {result && (
        <div className="result-container">
          <h2>Analysis Result</h2>

          <p>
            <strong>Status:</strong> {result.status}
          </p>

          {result.error_type && (
            <p>
              <strong>Error Type:</strong> {result.error_type}
            </p>
          )}

          {result.error_message && (
            <p>
              <strong>Error Message:</strong> {result.error_message}
            </p>
          )}

          {result.root_cause && (
            <div className="result-section">
              <h3>Root Cause Analysis</h3>
              <p>{result.root_cause}</p>
            </div>
          )}

          {result.repaired_code && (
            <div className="result-section">
              <h3>Repaired Code</h3>

              <pre>
                <code>{result.repaired_code}</code>
              </pre>
            </div>
          )}

          {result.message && (
            <p className="error-message">
              {result.message}
            </p>
          )}
        </div>
      )}
    </div>
  );
}

export default App;