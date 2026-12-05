import os
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from types import SimpleNamespace


DEFAULT_TIMEOUT_SECONDS = int(os.getenv("EXECUTION_TIMEOUT_SECONDS", "5"))
MAX_OUTPUT_CHARS = int(os.getenv("MAX_OUTPUT_CHARS", "16000"))
SANDBOX_MODE = os.getenv("SANDBOX_MODE", "isolated_subprocess").lower()


def _sanitized_env() -> dict:
    """
    Build a minimal environment for child Python execution so host secrets
    (LLM API keys, DB URLs, cloud tokens) are never exposed to user code.
    """
    env = {
        "PYTHONIOENCODING": "utf-8",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
    }
    if os.name == "nt":
        # Windows needs SystemRoot for basic Python/winsock DLL loading.
        for key in ("SYSTEMROOT", "WINDIR"):
            if key in os.environ:
                env[key] = os.environ[key]
    return env


def _truncate(text: str) -> str:
    if not text:
        return ""
    if len(text) <= MAX_OUTPUT_CHARS:
        return text
    return text[:MAX_OUTPUT_CHARS] + "\n... [output truncated for safety]"


def _run_subprocess(cmd, cwd: str, timeout: int):
    start = time.perf_counter()
    try:
        completed = subprocess.run(
            cmd,
            cwd=cwd,
            env=_sanitized_env(),
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        result = SimpleNamespace(
            returncode=completed.returncode,
            stdout=_truncate(completed.stdout),
            stderr=_truncate(completed.stderr),
            timed_out=False,
        )
    except subprocess.TimeoutExpired as exc:
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        stdout = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        timeout_msg = f"TimeoutError: Execution exceeded the {timeout}s sandbox limit."
        combined_stderr = f"{stderr.rstrip()}\n{timeout_msg}".strip()
        result = SimpleNamespace(
            returncode=124,
            stdout=_truncate(stdout),
            stderr=_truncate(combined_stderr),
            timed_out=True,
        )
    return result, duration_ms


def execute_code_isolated(code: str, timeout: int = DEFAULT_TIMEOUT_SECONDS, filename: str = "snippet.py"):
    """
    Execute untrusted Python code inside an ephemeral, auto-wiped temporary
    directory with Python isolated mode (-I), stripped env vars, and a hard timeout.
    Optionally uses an ephemeral Docker container if SANDBOX_MODE=docker.
    """
    run_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with tempfile.TemporaryDirectory(prefix="codemedic_sandbox_") as tmpdir:
        target_path = os.path.join(tmpdir, filename)
        with open(target_path, "w", encoding="utf-8") as handle:
            handle.write(code)

        if SANDBOX_MODE == "docker":
            cmd = [
                "docker",
                "run",
                "--rm",
                "--network=none",
                "--read-only",
                "--memory=128m",
                "--cpus=0.5",
                "--pids-limit=32",
                "-v",
                f"{tmpdir}:/workspace:ro",
                "-w",
                "/workspace",
                os.getenv("SANDBOX_DOCKER_IMAGE", "python:3.12-alpine"),
                "python",
                "-I",
                "-B",
                f"/workspace/{filename}",
            ]
        else:
            cmd = [sys.executable, "-I", "-B", target_path]

        result, duration_ms = _run_subprocess(cmd, cwd=tmpdir, timeout=timeout)

    return {
        "result": result,
        "timestamp": run_timestamp,
        "duration_ms": duration_ms,
        "sandbox_mode": SANDBOX_MODE,
    }


def execute_code(file_path: str, timeout: int = DEFAULT_TIMEOUT_SECONDS):
    """Backward-compatible file execution helper used by the CLI entrypoint."""
    print("[Execution Agent]")
    print("→ Running program...")
    run_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    abs_path = os.path.abspath(file_path)
    cwd = os.path.dirname(abs_path) or os.getcwd()
    cmd = [sys.executable, "-I", "-B", abs_path]
    result, duration_ms = _run_subprocess(cmd, cwd=cwd, timeout=timeout)
    print("✓ Program execution completed.\n")
    return {
        "result": result,
        "timestamp": run_timestamp,
        "duration_ms": duration_ms,
        "sandbox_mode": "isolated_subprocess",
    }
