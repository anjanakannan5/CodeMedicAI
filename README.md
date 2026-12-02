# 🩺 CodeMedicAI
### Autonomous AI-Powered Python Debugging & Code Repair System

CodeMedicAI is an AI-powered autonomous debugging assistant designed to identify, analyze, and repair Python runtime errors with minimal human intervention.

Instead of simply displaying error messages, CodeMedicAI uses a multi-agent architecture and a locally running Large Language Model (LLM) to investigate errors, understand their root causes, generate corrected code, and validate the proposed repairs through repeated execution.

The goal is to make debugging more intelligent, systematic, and automated.

## ✨ Key Features

- **Automated Error Detection:** Executes Python programs and identifies runtime errors, exceptions, and execution failures.
- **Intelligent Error Analysis:** Extracts error messages, exception types, traceback details, and relevant source code.
- **LLM-Based Root Cause Analysis:** Uses a locally hosted LLM to explain why an error occurred.
- **Autonomous Code Repair:** Generates corrected code based on the identified error and its context.
- **Iterative Repair Mechanism:** Executes the generated code again and attempts further repairs if necessary, within a configured attempt limit.
- **Repair Validation:** Checks whether the repaired program executes successfully and validates its output.
- **Error Logging:** Stores debugging information and execution history in an SQLite database.
- **Automated Repair Reports:** Generates reports containing error details and successful repair information.

## ⚙️ How It Works

CodeMedicAI follows an automated debugging and repair pipeline.

1. **Code Execution:** The Execution Agent runs the submitted Python program and captures its output or errors.
2. **Error Analysis:** The Analysis Agent examines the execution result and extracts relevant debugging information.
3. **Error Logging:** Detected errors are stored in the SQLite database for future reference.
4. **Root Cause Analysis:** The Root Cause Agent prepares a prompt, and the LLM generates an explanation of the underlying problem.
5. **Code Generation:** The Repair Agent requests corrected code from the LLM.
6. **Re-execution:** The generated code is saved and executed again.
7. **Validation:** The Validator Agent checks whether the repaired program successfully resolves the original issue.
8. **Final Report:** A repair report is generated when validation succeeds. If the repair fails, the system can proceed with another attempt within its configured limit.

## 🏗️ System Architecture

CodeMedicAI follows a modular, multi-agent architecture in which each agent is responsible for a specific debugging task.

| Component | Responsibility |
|---|---|
| Execution Agent | Executes Python code and captures results |
| Analysis Agent | Identifies exceptions and extracts debugging information |
| Root Cause Agent | Prepares prompts for LLM-based error explanation |
| Repair Agent | Generates corrected Python code |
| Repair Loop Agent | Coordinates iterative repair and execution |
| Validator Agent | Validates the generated repair |
| Database Module | Stores error logs using SQLite |
| Report Writer | Generates repair reports |

## 🛠️ Technology Stack

**Frontend**
- React
- Vite
- Axios
- JavaScript

**Backend**
- Python
- Flask
- Flask-CORS

**AI / LLM**
- Ollama
- Qwen 2.5 Coder (1.5B)

**Database**
- SQLite

**Other Tools**
- Python subprocess
- Git and GitHub

## 📂 Project Structure

```text
CodeMedicAI/
│
├── agents/
│   ├── execution_agent.py
│   ├── analysis_agent.py
│   ├── root_cause_agent.py
│   ├── repair_agent.py
│   ├── repair_loop_agent.py
│   └── validator_agent.py
│
├── database/
│   └── database.py
│
├── frontend/
│   └── React application
│
├── sandbox/
│   ├── user_code.py
│   └── repaired_user_code.py
│
├── tests/
│
├── api.py
├── main.py
├── llm_client.py
├── file_writer.py
├── report_writer.py
└── run_tests.py
```

## 🚀 Getting Started

### Prerequisites

- Python 3.10 or later
- Node.js and npm
- Ollama
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/anjanakannan5/CodeMedicAI.git
cd CodeMedicAI
```

### 2. Set Up the Python Backend

```bash
pip install flask flask-cors ollama
```

### 3. Set Up the LLM

Install Ollama and download the required model:

```bash
ollama pull qwen2.5-coder:1.5b
```

Ensure Ollama is running before starting the application.

### 4. Start the Backend

From the project root:

```bash
python api.py
```

The Flask backend runs at:

`http://127.0.0.1:5000`

### 5. Set Up the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local development URL displayed by Vite in your browser.

## 🔮 Future Enhancements

- Support for additional programming languages.
- Advanced static code analysis before execution.
- Improved repair validation using test cases.
- Persistent debugging history with error analytics.
- Support for more LLM models.
- Enhanced repair accuracy through contextual debugging and feedback.

## 👩‍💻 Author

**Anjana Kannan**

GitHub: [@anjanakannan5](https://github.com/anjanakannan5)

---

*CodeMedicAI — Detect. Diagnose. Repair.*
