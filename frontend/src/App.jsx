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

  const handleDiagnose = () => {
    alert("CodeMedic AI is analyzing your code...");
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
          <span className="status">Ready</span>
        </div>

        <textarea
          value={code}
          onChange={(e) => setCode(e.target.value)}
          placeholder="Paste your Python code here..."
          spellCheck="false"
        />
      </div>

      <button className="diagnose-btn" onClick={handleDiagnose}>
        Diagnose & Repair
      </button>
    </div>
  );
}

export default App;