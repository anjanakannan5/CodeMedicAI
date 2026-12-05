import os
import re


def get_line_number(stderr: str, target_filename: str = ""):
    """
    Extract the deepest relevant line number from a Python traceback.
    Prefers frames matching target_filename when available.
    """
    if not stderr:
        return None

    target_base = os.path.basename(target_filename) if target_filename else ""
    all_lines = []
    target_lines = []

    for line in stderr.splitlines():
        stripped = line.strip()
        if stripped.startswith("File "):
            match = re.search(r"line\s+(\d+)", stripped)
            if match:
                num = match.group(1)
                all_lines.append(num)
                if target_base and target_base in stripped:
                    target_lines.append(num)

    if target_lines:
        return target_lines[-1]
    if all_lines:
        return all_lines[-1]
    return None


def get_source_code(file_path: str, line_number, code_override: str = None):
    if code_override is not None:
        full_source = code_override
    else:
        with open(file_path, "r", encoding="utf-8") as file:
            full_source = file.read()

    source = None
    lines = full_source.splitlines()
    if line_number is not None:
        try:
            idx = int(line_number)
            if 0 < idx <= len(lines):
                source = lines[idx - 1]
        except ValueError:
            source = None
    return full_source, source


def analyze_code(execution_report, file_path: str, code_override: str = None):
    print("[Analysis Agent]")
    print("→ Analyzing execution result...")
    result = execution_report["result"]
    file_name = os.path.basename(file_path)

    if result.returncode != 0:
        stderr_lines = [ln for ln in (result.stderr or "").splitlines() if ln.strip()]
        err = stderr_lines[-1] if stderr_lines else "ExecutionError: Unknown error"
        if ":" in err:
            error_type, error_message = err.split(":", 1)
            error_type = error_type.strip()
            error_message = error_message.strip()
        else:
            error_type = "ExecutionError"
            error_message = err.strip()

        line_number = get_line_number(result.stderr or "", file_name)
        full_source, source = get_source_code(file_path, line_number, code_override=code_override)

        print("✗ Error Detected.\n")
        print("Error Details\n-------------")
        print(f"- Exception : {error_type}")
        print(f"- Line      : {line_number}")
        print(f"- File      : {file_name}\n")

        return {
            "status": "failed",
            "exception_type": error_type,
            "error_message": error_message,
            "line_number": line_number,
            "file_name": file_name,
            "source_code": source,
            "full_source_code": full_source,
            "traceback": result.stderr or "",
            "timestamp": execution_report["timestamp"],
            "duration_ms": execution_report.get("duration_ms", 0),
        }

    print("✓ No errors found.\n")
    return {
        "status": "success",
        "output": result.stdout or "",
        "duration_ms": execution_report.get("duration_ms", 0),
    }
