# CodeMedicAI

### Privacy-First Autonomous AI Python Debugging & Code Repair System

CodeMedicAI is a security-hardened, multi-agent Python debugging and automated code repair platform. It combines **AST-level pre-execution safety**, **local secret redaction**, **ephemeral sandboxed execution**, **real-time SSE pipeline streaming**, and **test-driven repair validation** inside an IDE-grade React + Monaco web interface.

---

## Security & Confidentiality Model

CodeMedicAI is built so developers can safely inspect and repair proprietary code snippets:

1. **Zero-Retention Guest Mode (Default ON):** Anyone can triage code anonymously with zero login; guest sessions enforce Zero-Retention on the server so source code, tracebacks, and repaired patches are never persisted to SQLite or disk.
2. **Optional Private Case Vault (`security/auth.py`):** Signed-in engineers (`POST /auth/register`, `POST /auth/login`) can optionally disable Zero-Retention to archive repairs in a strict `user_id`-isolated vault backed by PBKDF2 password hashing and HMAC-signed tokens.
2. **Local Secret & Credential Scrubber:** Before any prompt is sent to an LLM (or logged when Zero-Retention is off), `security/secret_scrubber.py` detects and masks API keys (OpenAI, GitHub, AWS, Google, Slack, Stripe), JWTs, database URLs, private keys, emails, and credential assignments—restoring them locally only in the final diff returned to the user.
3. **Pre-Execution AST Security Policy:** `security/ast_scanner.py` inspects both user code and LLM-generated repairs before execution, blocking unsafe modules (`subprocess`, `socket`, `ctypes`, network clients) and reflection escapes (`__subclasses__`, `os.environ`).
4. **Isolated Sandbox Execution:** `agents/execution_agent.py` executes code in ephemeral `tempfile.TemporaryDirectory()` workspaces with Python isolated mode (`python -I -B`), hard timeouts, output truncation, and stripped environment variables (preventing child code from reading host API keys). Supports optional `SANDBOX_MODE=docker`.
5. **Multi-Provider LLM Router:** Run 100% locally with **Ollama** (zero external data egress) or configure **Gemini**, **Groq**, or **OpenAI** via environment variables for cloud deployment.

---

## Key Features

- **Real-Time SSE Agent Pipeline:** Live telemetry across `AST Security Scan → Secret Scrubber → Isolated Sandbox → Traceback Localization → Root Cause Analysis → Autonomous Repair Loop → Validation`.
- **Monaco Editor + Side-by-Side Diff Viewer:** Syntax-highlighted Python editor paired with red/green line-by-line diffing, one-click **Apply to Editor**, `.py` / `.patch` downloads, and Markdown audit report export.
- **Test-Driven & Minimal-Diff Validation:** Optional Python `assert` / test cases must pass inside the sandbox after repair, and `difflib` similarity checks prevent destructive rewrites.
- **History & Anonymous Analytics:** View aggregate repair rates and exception breakdowns, plus optional saved sessions with one-click history wipe (`DELETE /history`).

---

## Architecture

| Component | Responsibility |
|---|---|
| `security/ast_scanner.py` | Pre-execution static AST guard blocking unsafe imports & calls |
| `security/secret_scrubber.py` | Regex credential/PII redactor with local restoration |
| `agents/execution_agent.py` | Ephemeral sandbox execution (`-I`, stripped env, timeout, optional Docker) |
| `agents/analysis_agent.py` | Deepest-frame traceback extraction & source localization |
| `agents/root_cause_agent.py` | Structured Root Cause / Explanation / Fix prompt builder |
| `agents/repair_agent.py` | Minimal-change Python patch prompt generator |
| `agents/validator_agent.py` | Syntax, diff-similarity, output, and user-test validation |
| `agents/repair_loop_agent.py` | Stateless iterative repair loop with SSE event emission |
| `llm_client.py` | Provider-agnostic LLM client (`ollama`, `gemini`, `groq`, `openai`) |
| `database/database.py` | Zero-retention-aware SQLite storage & anonymous metrics |
| `api.py` | Hardened Flask API (`/health`, `/samples`, `/diagnose`, `/diagnose/stream`, `/history`, `/stats`) |

---

## Local Setup

### 1. Backend

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

For **local zero-egress mode** (default), ensure Ollama is running with a coding model:

```bash
ollama pull qwen2.5-coder:1.5b
```

Start the API server:

```bash
python api.py
```

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

---

## Running Tests & Checks

```bash
# Backend unit & API tests
pytest tests_unit -v

# Frontend lint & production build
cd frontend
npm run lint
npm run build
```

---

## Cloud Deployment Guide

1. **Frontend (Vercel / Netlify):**
   - Root directory: `frontend`
   - Build command: `npm run build` (`frontend/vercel.json` included)
   - Environment variable: `VITE_API_URL=https://your-backend-url`
2. **Backend (Render / Railway / Fly.io / Docker VPS):**
   - Uses the included `Dockerfile` (`gunicorn` on port `5000`, non-root user)
   - Set `LLM_PROVIDER=gemini` (or `groq` / `openai`) and the corresponding API key
   - Set `AUTH_SECRET_KEY` to a strong random secret for optional Private Case Vault tokens
   - Set `CORS_ORIGINS=https://your-frontend-domain.vercel.app`
   - Set `SANDBOX_MODE=isolated_subprocess` (or `docker` on a Docker-capable host)
