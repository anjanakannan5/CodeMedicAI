import ast
import difflib
from agents import execution_agent


def compute_similarity(original_code: str, repaired_code: str) -> float:
    if not original_code or not repaired_code:
        return 0.0
    return round(difflib.SequenceMatcher(None, original_code, repaired_code).ratio(), 3)


def validate_repair(
    original_analysis,
    repair_execution,
    repaired_code: str = "",
    test_code: str = "",
):
    print("[Validation Agent]")
    result = repair_execution["result"]

    if getattr(result, "timed_out", False):
        return {
            "valid": False,
            "reason": "Repaired program timed out in sandbox.",
            "similarity": 0.0,
        }

    # 1. Repaired code must execute cleanly
    if result.returncode != 0:
        return {
            "valid": False,
            "reason": f"Program execution failed (exit code {result.returncode}).",
            "similarity": 0.0,
        }

    output = (result.stdout or "").strip()
    if "Traceback" in output:
        return {
            "valid": False,
            "reason": "Program stdout still contains a traceback.",
            "similarity": 0.0,
        }

    # 2. Syntax & intent-preservation check
    original_code = original_analysis.get("full_source_code", "")
    similarity = compute_similarity(original_code, repaired_code) if repaired_code else 1.0

    if repaired_code:
        try:
            ast.parse(repaired_code)
        except SyntaxError as exc:
            return {
                "valid": False,
                "reason": f"Repaired code has invalid Python syntax: {exc}",
                "similarity": similarity,
            }

        orig_lines = [ln for ln in original_code.splitlines() if ln.strip()]
        rep_lines = [ln for ln in repaired_code.splitlines() if ln.strip()]
        if len(orig_lines) >= 1 and len(rep_lines) == 0:
            return {
                "valid": False,
                "reason": "Repaired code is empty.",
                "similarity": similarity,
            }
        # Reject unrelated rewrites even on short snippets when no explicit test suite dictates new functions
        min_similarity = 0.18 if test_code.strip() else 0.25
        if similarity < min_similarity:
            return {
                "valid": False,
                "reason": f"Repair drifted too far from original code intent (similarity {similarity}).",
                "similarity": similarity,
            }

    # 3. Require stdout when original program had print() calls and no test_code is used
    has_print = "print(" in original_code
    if not test_code.strip() and has_print and output == "":
        return {
            "valid": False,
            "reason": "Original program had print statements, but repaired program produced no output.",
            "similarity": similarity,
        }

    # 4. Run optional user/validation assertions inside the isolated sandbox
    if test_code and test_code.strip():
        combined = f"{repaired_code}\n\n# --- Validation Tests ---\n{test_code.strip()}\n"
        test_exec = execution_agent.execute_code_isolated(combined, filename="test_runner.py")
        test_res = test_exec["result"]
        if test_res.returncode != 0:
            err_tail = (test_res.stderr or "").strip().splitlines()[-1:] or ["Test assertion failed"]
            return {
                "valid": False,
                "reason": f"Validation tests failed: {err_tail[0]}",
                "similarity": similarity,
                "test_stderr": test_res.stderr,
            }

    return {
        "valid": True,
        "reason": "Repair validated successfully.",
        "similarity": similarity,
    }
