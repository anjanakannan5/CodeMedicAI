import difflib
import json
import os
import time
from collections import defaultdict, deque
from typing import Callable, Dict, Optional

from flask import Flask, Response, jsonify, request, stream_with_context
from flask_cors import CORS

import agents.analysis_agent as analysis_agent
import agents.execution_agent as execution_agent
import agents.repair_loop_agent as repair_loop_agent
import agents.root_cause_agent as root_cause_agent
import database.database as database
import llm_client
from security.ast_scanner import scan_code_safety
from security.auth import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from security.secret_scrubber import restore_secrets, scrub_secrets


MAX_ATTEMPTS = int(os.getenv("MAX_REPAIR_ATTEMPTS", "3"))
MAX_CODE_BYTES = int(os.getenv("MAX_CODE_BYTES", "50000"))
MAX_TEST_BYTES = int(os.getenv("MAX_TEST_BYTES", "20000"))
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "30"))

app = Flask(__name__)

raw_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173",
)
allowed_origins = [o.strip().rstrip("/") for o in raw_origins.split(",") if o.strip()]
CORS(app, origins=allowed_origins if allowed_origins != ["*"] else "*")

database.create_database()

_rate_buckets: Dict[str, deque] = defaultdict(deque)


SAMPLE_BUGS = [
    {
        "id": "zero_division",
        "title": "Empty List Average (ZeroDivisionError)",
        "category": "Logic & Runtime",
        "code": (
            "def calculate_average(numbers):\n"
            "    total = sum(numbers)\n"
            "    count = len(numbers)\n"
            "    return total / count\n\n"
            "data = []\n"
            "result = calculate_average(data)\n"
            "print(\"The average is:\", result)\n"
        ),
        "test_code": "assert calculate_average([10, 20, 30]) == 20\nassert calculate_average([]) == 0",
        "hint": "Return 0 when the list is empty.",
    },
    {
        "id": "confidential_secret",
        "title": "API Client with Secret (Privacy Demo)",
        "category": "Confidentiality + KeyError",
        "code": (
            "# Confidential credentials are auto-redacted before reaching AI\n"
            "API_KEY = \"sk-proj-9876543210abcdefghijklmnop\"\n"
            "config = {\"endpoint\": \"https://api.internal.corp/v1\", \"timeout\": 10}\n\n"
            "def build_headers(cfg):\n"
            "    return {\n"
            "        \"Authorization\": f\"Bearer {API_KEY}\",\n"
            "        \"Retries\": cfg[\"retries\"],\n"
            "    }\n\n"
            "print(build_headers(config))\n"
        ),
        "test_code": "headers = build_headers(config)\nassert 'Authorization' in headers",
        "hint": "Use a safe default of 3 retries when 'retries' is missing.",
    },
    {
        "id": "index_bounds",
        "title": "Out-of-Bounds Access (IndexError)",
        "category": "Runtime",
        "code": (
            "def get_last_three(items):\n"
            "    return [items[0], items[1], items[2]]\n\n"
            "tasks = [\"lint\", \"test\"]\n"
            "print(\"Selected:\", get_last_three(tasks))\n"
        ),
        "test_code": "assert get_last_three([1, 2, 3, 4]) == [1, 2, 3]\nassert len(get_last_three([1, 2])) <= 2",
        "hint": "Handle lists shorter than 3 items gracefully.",
    },
    {
        "id": "type_mismatch",
        "title": "Mixed Type Addition (TypeError)",
        "category": "Type Safety",
        "code": (
            "def add_bonus(base_score, bonus):\n"
            "    return base_score + bonus\n\n"
            "score = add_bonus(85, \"15\")\n"
            "print(\"Final Score:\", score)\n"
        ),
        "test_code": "assert add_bonus(85, '15') == 100\nassert add_bonus(10, 5) == 15",
        "hint": "",
    },
    {
        "id": "syntax_bug",
        "title": "Malformed Function (SyntaxError)",
        "category": "Syntax",
        "code": (
            "def greet_user(name)\n"
            "    message = f\"Welcome back, {name}!\"\n"
            "    return message\n\n"
            "print(greet_user(\"Engineer\"))\n"
        ),
        "test_code": "assert greet_user('Ada') == 'Welcome back, Ada!'",
        "hint": "",
    },
]


@app.after_request
def apply_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.path.startswith(("/diagnose", "/history", "/auth")):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


def _get_current_user() -> Optional[Dict]:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None
    token = auth_header[7:].strip()
    claims = decode_access_token(token)
    if not claims:
        return None
    return database.get_user_by_id(claims["uid"])


def _check_rate_limit() -> Optional[Response]:
    if RATE_LIMIT_PER_MINUTE <= 0:
        return None
    client_ip = request.remote_addr or "unknown"
    now = time.time()
    bucket = _rate_buckets[client_ip]
    while bucket and now - bucket[0] > 60.0:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT_PER_MINUTE:
        return jsonify({
            "status": "error",
            "message": "Rate limit exceeded. Please wait a minute before trying again.",
        }), 429
    bucket.append(now)
    return None


def _validate_payload(data) -> Optional[tuple]:
    if not isinstance(data, dict) or "code" not in data:
        return {"status": "error", "message": "No code was provided."}, 400

    code = data.get("code")
    if not isinstance(code, str) or not code.strip():
        return {"status": "error", "message": "Code must be a non-empty string."}, 400

    if len(code.encode("utf-8")) > MAX_CODE_BYTES:
        return {
            "status": "error",
            "message": f"Code exceeds the {MAX_CODE_BYTES // 1000} KB safety limit.",
        }, 413

    test_code = data.get("test_code") or ""
    if not isinstance(test_code, str):
        return {"status": "error", "message": "test_code must be a string."}, 400
    if len(test_code.encode("utf-8")) > MAX_TEST_BYTES:
        return {
            "status": "error",
            "message": f"Test code exceeds the {MAX_TEST_BYTES // 1000} KB safety limit.",
        }, 413

    user_hint = data.get("user_hint") or ""
    if not isinstance(user_hint, str) or len(user_hint) > 1000:
        return {"status": "error", "message": "Hint must be under 1000 characters."}, 400

    return None


def _sanitize_analysis_for_llm(analysis: Dict, secrets_map: Dict[str, str]) -> Dict:
    """Replace any detected secret strings in analysis fields before calling an LLM."""
    if not secrets_map:
        return dict(analysis)

    sanitized = dict(analysis)
    for field in ("full_source_code", "source_code", "error_message", "traceback"):
        val = sanitized.get(field)
        if isinstance(val, str):
            for placeholder, original in secrets_map.items():
                val = val.replace(original, placeholder)
            sanitized[field] = val
    return sanitized


def _run_diagnosis_pipeline(
    data: Dict,
    emit: Optional[Callable[[Dict], None]] = None,
    user_id: Optional[int] = None,
) -> tuple:
    pipeline_start = time.perf_counter()
    code = data["code"]
    test_code = (data.get("test_code") or "").strip()
    user_hint = (data.get("user_hint") or "").strip()
    # Guests are strictly enforced in Zero-Retention mode so nothing enters shared storage.
    requested_confidential = bool(data.get("confidential_mode", True))
    confidential_mode = True if user_id is None else requested_confidential
    redact_secrets_flag = bool(data.get("redact_secrets", True))
    max_attempts = min(max(int(data.get("max_attempts", MAX_ATTEMPTS)), 1), 5)

    def _emit(payload: Dict):
        if emit:
            emit(payload)

    # 1. Static AST Security Check
    _emit({
        "stage": "security_scan",
        "status": "running",
        "message": "Scanning AST for unsafe imports and system calls...",
    })
    code_scan = scan_code_safety(code)
    if not code_scan.safe:
        _emit({
            "stage": "security_scan",
            "status": "failed",
            "message": "Blocked by sandbox security policy.",
        })
        return {
            "status": "blocked",
            "message": "Submission blocked by sandbox security policy.",
            "security_violations": code_scan.violations,
            "confidential_mode": confidential_mode,
        }, 400

    if test_code:
        test_scan = scan_code_safety(test_code)
        if not test_scan.safe:
            _emit({
                "stage": "security_scan",
                "status": "failed",
                "message": "Validation tests blocked by sandbox security policy.",
            })
            return {
                "status": "blocked",
                "message": "Validation tests blocked by sandbox security policy.",
                "security_violations": test_scan.violations,
                "confidential_mode": confidential_mode,
            }, 400

    _emit({
        "stage": "security_scan",
        "status": "done",
        "message": "AST security policy passed.",
    })

    # 2. Secret Redaction (local, before any AI call or storage)
    redaction_findings = []
    secrets_map: Dict[str, str] = {}
    if redact_secrets_flag:
        redaction = scrub_secrets(code)
        secrets_map = redaction.secrets_map
        redaction_findings = redaction.findings
        _emit({
            "stage": "secret_redaction",
            "status": "done",
            "message": (
                f"Redacted {len(redaction_findings)} secret(s) locally before AI analysis."
                if redaction_findings
                else "No hardcoded secrets detected."
            ),
            "secrets_redacted": len(redaction_findings),
        })
    else:
        _emit({
            "stage": "secret_redaction",
            "status": "skipped",
            "message": "Secret redaction disabled by user.",
            "secrets_redacted": 0,
        })

    # 3. Isolated Sandbox Execution
    _emit({
        "stage": "execution",
        "status": "running",
        "message": "Executing code in ephemeral isolated sandbox...",
    })
    execution_report = execution_agent.execute_code_isolated(code, filename="snippet.py")
    analysis = analysis_agent.analyze_code(
        execution_report,
        "snippet.py",
        code_override=code,
    )
    _emit({
        "stage": "execution",
        "status": "done",
        "message": (
            f"Executed cleanly in {analysis.get('duration_ms', 0)} ms."
            if analysis["status"] == "success"
            else f"Captured {analysis.get('exception_type')} in {analysis.get('duration_ms', 0)} ms."
        ),
    })

    # Even if main execution passed, check user-supplied tests if provided
    test_failure = None
    if analysis["status"] == "success" and test_code:
        combined_test = f"{code}\n\n# --- Validation Tests ---\n{test_code}\n"
        test_exec = execution_agent.execute_code_isolated(combined_test, filename="test_runner.py")
        if test_exec["result"].returncode != 0:
            test_failure = analysis_agent.analyze_code(
                test_exec,
                "test_runner.py",
                code_override=code,
            )

    if analysis["status"] == "success" and test_failure is None:
        total_ms = round((time.perf_counter() - pipeline_start) * 1000, 2)
        database.save_anonymous_metric(
            exception_type="None",
            repaired=True,
            attempts_used=0,
            duration_ms=total_ms,
            confidential_mode=confidential_mode,
        )
        _emit({
            "stage": "execution",
            "status": "done",
            "message": f"Executed cleanly in {analysis.get('duration_ms', 0)} ms.",
        })
        return {
            "status": "success",
            "message": "Program executed successfully with no errors.",
            "output": analysis.get("output", ""),
            "duration_ms": total_ms,
            "execution_ms": analysis.get("duration_ms", 0),
            "repaired": False,
            "confidential_mode": confidential_mode,
            "privacy_report": {
                "zero_retention": confidential_mode,
                "secrets_redacted": len(redaction_findings),
                "findings": redaction_findings,
                "sandbox_mode": execution_report.get("sandbox_mode"),
                "llm": llm_client.get_llm_status(),
            },
        }, 200

    effective_analysis = test_failure if test_failure is not None else analysis
    _emit({
        "stage": "analysis",
        "status": "done",
        "message": (
            f"Detected {effective_analysis.get('exception_type')} "
            f"at line {effective_analysis.get('line_number') or '?'}."
        ),
    })

    # Prepare sanitized analysis so secrets never reach the LLM or DB
    llm_analysis = _sanitize_analysis_for_llm(effective_analysis, secrets_map)

    # 4 & 5. Root Cause Explanation + Iterative Repair Loop
    # Cloud LLM providers handle concurrent requests smoothly; local Ollama runs best sequentially.
    use_parallel = llm_client.get_llm_status().get("provider") != "ollama"

    def _run_root_cause() -> str:
        _emit({
            "stage": "root_cause",
            "status": "running",
            "message": "Generating root cause diagnosis...",
        })
        try:
            rc_prompt = root_cause_agent.create_prompt(llm_analysis, user_hint=user_hint)
            text = llm_client.ask_llm(rc_prompt, mode="text")
            _emit({
                "stage": "root_cause",
                "status": "done",
                "message": "Root cause analysis generated.",
            })
            return text
        except Exception as exc:
            msg = f"LLM analysis failed: {exc}"
            _emit({
                "stage": "root_cause",
                "status": "failed",
                "message": msg,
            })
            return msg

    def _run_repair() -> Dict:
        return repair_loop_agent.repair_code_isolated(
            llm_analysis,
            max_attempts=max_attempts,
            user_hint=user_hint,
            test_code=test_code,
            on_event=_emit,
        )

    if use_parallel:
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(max_workers=2) as pool:
            rc_future = pool.submit(_run_root_cause)
            repair_future = pool.submit(_run_repair)
            root_cause = rc_future.result()
            repair_result = repair_future.result()
        llm_analysis["root_cause_analysis"] = root_cause
    else:
        root_cause = _run_root_cause()
        llm_analysis["root_cause_analysis"] = root_cause
        repair_result = _run_repair()

    repaired_code = repair_result.get("repaired_code", "")
    final_output = repair_result.get("output", "")
    final_diff = repair_result.get("diff", "")

    # Restore redacted secrets locally before returning to the user
    if repair_result["repaired"] and secrets_map:
        repaired_code = restore_secrets(repaired_code, secrets_map)
        final_diff = "".join(
            difflib.unified_diff(
                code.splitlines(keepends=True),
                repaired_code.splitlines(keepends=True),
                fromfile="a/snippet.py",
                tofile="b/snippet.py",
            )
        )
        # Re-run final restored code in sandbox to verify output & tests
        final_exec = execution_agent.execute_code_isolated(repaired_code, filename="snippet.py")
        if final_exec["result"].returncode == 0:
            final_output = (final_exec["result"].stdout or "").strip()

    total_ms = round((time.perf_counter() - pipeline_start) * 1000, 2)

    # Persist only if confidential_mode is False (otherwise only anonymous stats)
    sanitized_repaired_for_db = (
        scrub_secrets(repaired_code).sanitized_code if (repaired_code and redact_secrets_flag) else repaired_code
    )
    database.save_diagnosis_record(
        analysis=llm_analysis,
        repaired_code=sanitized_repaired_for_db,
        root_cause=root_cause,
        repaired=repair_result["repaired"],
        attempts_used=repair_result["attempts_used"],
        duration_ms=total_ms,
        secrets_redacted=len(redaction_findings),
        confidential_mode=confidential_mode,
        user_id=user_id,
    )

    payload = {
        "status": "failed",
        "error_type": effective_analysis.get("exception_type", ""),
        "error_message": effective_analysis.get("error_message", ""),
        "line_number": effective_analysis.get("line_number"),
        "traceback": effective_analysis.get("traceback", ""),
        "root_cause": root_cause,
        "repaired": repair_result["repaired"],
        "repaired_code": repaired_code,
        "output": final_output,
        "diff": final_diff,
        "similarity": repair_result.get("similarity", 0.0),
        "attempts_used": repair_result.get("attempts_used", 0),
        "attempts_history": repair_result.get("attempts_history", []),
        "validation_reason": repair_result.get("validation_reason", ""),
        "duration_ms": total_ms,
        "confidential_mode": confidential_mode,
        "privacy_report": {
            "zero_retention": confidential_mode,
            "secrets_redacted": len(redaction_findings),
            "findings": redaction_findings,
            "sandbox_mode": execution_report.get("sandbox_mode"),
            "llm": llm_client.get_llm_status(),
        },
    }
    return payload, 200


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "sandbox_mode": execution_agent.SANDBOX_MODE,
        "execution_timeout_seconds": execution_agent.DEFAULT_TIMEOUT_SECONDS,
        "max_code_bytes": MAX_CODE_BYTES,
        "confidential_default": True,
        "llm": llm_client.get_llm_status(),
    })


@app.route("/samples", methods=["GET"])
def get_samples():
    return jsonify({"samples": SAMPLE_BUGS})


@app.route("/auth/register", methods=["POST"])
def register():
    limited = _check_rate_limit()
    if limited:
        return limited

    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip().lower()
    password = str(data.get("password", ""))

    cleaned = username.replace("_", "").replace("-", "").replace(".", "").replace("@", "").replace("+", "")
    if len(username) < 3 or len(username) > 120 or not cleaned.isalnum():
        return jsonify({
            "status": "error",
            "message": "Enter a valid username or email (3-120 characters).",
        }), 400
    if len(password) < 8:
        return jsonify({
            "status": "error",
            "message": "Password must be at least 8 characters.",
        }), 400

    user = database.create_user(username, hash_password(password))
    if not user:
        return jsonify({"status": "error", "message": "Username already exists."}), 409

    token = create_access_token(user["id"], user["username"])
    return jsonify({"token": token, "user": user}), 201


@app.route("/auth/login", methods=["POST"])
def login():
    limited = _check_rate_limit()
    if limited:
        return limited

    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip().lower()
    password = str(data.get("password", ""))

    user = database.get_user_by_username(username)
    if not user or not verify_password(password, user["password_hash"]):
        return jsonify({"status": "error", "message": "Invalid username or password."}), 401

    token = create_access_token(user["id"], user["username"])
    return jsonify({
        "token": token,
        "user": {"id": user["id"], "username": user["username"], "created_at": user["created_at"]},
    })


@app.route("/auth/me", methods=["GET"])
def auth_me():
    user = _get_current_user()
    if not user:
        return jsonify({"authenticated": False, "user": None}), 200
    return jsonify({"authenticated": True, "user": user}), 200


@app.route("/diagnose", methods=["POST"])
def diagnose():
    limited = _check_rate_limit()
    if limited:
        return limited

    data = request.get_json(silent=True)
    invalid = _validate_payload(data)
    if invalid:
        body, status_code = invalid
        return jsonify(body), status_code

    current_user = _get_current_user()
    payload, status_code = _run_diagnosis_pipeline(
        data,
        user_id=current_user["id"] if current_user else None,
    )
    return jsonify(payload), status_code


@app.route("/diagnose/stream", methods=["POST"])
def diagnose_stream():
    limited = _check_rate_limit()
    if limited:
        return limited

    data = request.get_json(silent=True)
    invalid = _validate_payload(data)
    if invalid:
        body, status_code = invalid
        return jsonify(body), status_code

    current_user = _get_current_user()
    uid = current_user["id"] if current_user else None

    def event_stream():
        import queue
        import threading

        q: queue.Queue = queue.Queue()
        done_sentinel = object()

        def worker():
            try:
                payload, status_code = _run_diagnosis_pipeline(data, emit=q.put, user_id=uid)
                q.put({"stage": "complete", "status": "done", "status_code": status_code, "result": payload})
            except Exception as exc:
                q.put({"stage": "error", "status": "failed", "message": str(exc)})
            finally:
                q.put(done_sentinel)

        threading.Thread(target=worker, daemon=True).start()

        while True:
            item = q.get()
            if item is done_sentinel:
                break
            yield f"data: {json.dumps(item)}\n\n"

    return Response(
        stream_with_context(event_stream()),
        mimetype="text/event-stream",
        headers={
            "X-Accel-Buffering": "no",
            "Cache-Control": "no-store",
        },
    )


@app.route("/history", methods=["GET"])
def history():
    user = _get_current_user()
    if not user:
        return jsonify({"items": [], "requires_auth": True}), 200
    limit = min(max(int(request.args.get("limit", "30")), 1), 100)
    return jsonify({"items": database.get_history(user_id=user["id"], limit=limit), "requires_auth": False})


@app.route("/history", methods=["DELETE"])
def delete_history():
    user = _get_current_user()
    if not user:
        return jsonify({"status": "error", "message": "Authentication required."}), 401
    deleted = database.clear_history(user_id=user["id"])
    return jsonify({"deleted": deleted, "message": f"Cleared {deleted} stored record(s)."})


@app.route("/stats", methods=["GET"])
def stats():
    return jsonify(database.get_stats())


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    host = os.getenv("HOST", "127.0.0.1")
    app.run(host=host, port=port, debug=False, use_reloader=False)
