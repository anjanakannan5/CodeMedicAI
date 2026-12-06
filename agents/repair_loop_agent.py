import difflib
from typing import Callable, Dict, List, Optional

import agents.analysis_agent as analysis_agent
import agents.execution_agent as execution_agent
import agents.repair_agent as repair_agent
import agents.validator_agent as validator_agent
import file_writer
import llm_client
import report_writer
from security.ast_scanner import scan_code_safety


def build_unified_diff(original_code: str, repaired_code: str, filename: str = "snippet.py") -> str:
    diff_lines = difflib.unified_diff(
        original_code.splitlines(keepends=True),
        repaired_code.splitlines(keepends=True),
        fromfile=f"a/{filename}",
        tofile=f"b/{filename}",
    )
    return "".join(diff_lines)


def repair_code_isolated(
    initial_analysis: Dict,
    max_attempts: int = 3,
    user_hint: str = "",
    test_code: str = "",
    on_event: Optional[Callable[[Dict], None]] = None,
) -> Dict:
    """
    Isolated, stateless repair loop used by the web API.
    Never writes to shared global files on disk.
    """
    current_analysis = dict(initial_analysis)
    original_code = initial_analysis.get("full_source_code", "")
    attempts_history: List[Dict] = []

    for attempt in range(1, max_attempts + 1):
        if on_event:
            on_event({
                "stage": "repair",
                "status": "running",
                "attempt": attempt,
                "max_attempts": max_attempts,
                "message": f"Repair Agent generating candidate patch ({attempt}/{max_attempts})...",
            })

        repair_prompt = repair_agent.create_repair_prompt(
            current_analysis,
            user_hint=user_hint,
            test_code=test_code,
        )
        repaired_code = llm_client.ask_llm(repair_prompt, mode="code")
        if on_event:
            on_event({
                "stage": "repair",
                "status": "done",
                "attempt": attempt,
                "message": f"Candidate patch {attempt}/{max_attempts} generated.",
            })
            on_event({
                "stage": "validation",
                "status": "running",
                "attempt": attempt,
                "message": f"Validating patch {attempt}/{max_attempts} in sandbox...",
            })

        # Security check on LLM-generated code before executing it
        safety = scan_code_safety(repaired_code)
        if not safety.safe:
            reason = "Generated repair blocked by AST security policy: " + "; ".join(safety.violations)
            attempts_history.append({
                "attempt": attempt,
                "valid": False,
                "reason": reason,
                "duration_ms": 0,
            })
            if on_event:
                on_event({
                    "stage": "validation",
                    "status": "failed",
                    "attempt": attempt,
                    "message": reason,
                })
            continue

        repair_execution = execution_agent.execute_code_isolated(repaired_code)
        validation = validator_agent.validate_repair(
            initial_analysis,
            repair_execution,
            repaired_code=repaired_code,
            test_code=test_code,
        )

        attempt_record = {
            "attempt": attempt,
            "valid": validation["valid"],
            "reason": validation["reason"],
            "similarity": validation.get("similarity", 0.0),
            "duration_ms": repair_execution.get("duration_ms", 0),
        }
        attempts_history.append(attempt_record)

        if validation["valid"]:
            output = (repair_execution["result"].stdout or "").strip()
            diff_text = build_unified_diff(original_code, repaired_code)
            if on_event:
                on_event({
                    "stage": "validation",
                    "status": "done",
                    "attempt": attempt,
                    "message": f"Validated on attempt {attempt} (similarity {validation.get('similarity', 1.0)}).",
                })
            return {
                "repaired": True,
                "repaired_code": repaired_code,
                "output": output,
                "attempts_used": attempt,
                "attempts_history": attempts_history,
                "similarity": validation.get("similarity", 1.0),
                "diff": diff_text,
                "validation_reason": validation["reason"],
            }

        if on_event:
            on_event({
                "stage": "validation",
                "status": "retry",
                "attempt": attempt,
                "message": f"Attempt {attempt} rejected: {validation['reason']}",
            })

        # Feed the new execution failure into the next repair attempt
        if repair_execution["result"].returncode != 0:
            current_analysis = analysis_agent.analyze_code(
                repair_execution,
                "snippet.py",
                code_override=repaired_code,
            )
        else:
            # Passed execution but failed validator (e.g. failed test_code or empty output)
            current_analysis = {
                **current_analysis,
                "exception_type": "ValidationError",
                "error_message": validation["reason"],
                "full_source_code": repaired_code,
                "traceback": validation.get("test_stderr") or validation["reason"],
            }

    final_reason = attempts_history[-1]["reason"] if attempts_history else "Max attempts reached."
    if on_event:
        on_event({
            "stage": "validation",
            "status": "failed",
            "attempt": max_attempts,
            "message": final_reason,
        })

    return {
        "repaired": False,
        "repaired_code": "",
        "output": "",
        "attempts_used": max_attempts,
        "attempts_history": attempts_history,
        "similarity": 0.0,
        "diff": "",
        "validation_reason": final_reason,
    }


def repair_program(current_analysis, repaired_file, max_attempts):
    """Backward-compatible CLI repair loop used by main.py and run_tests.py."""
    root_cause = current_analysis.get("root_cause_analysis", "Root cause analysis could not be generated.")

    for attempt in range(max_attempts):
        print("\n[Repair Agent]")
        print("----------------------------------------")
        print(f"    Repair Attempt {attempt + 1}/{max_attempts}")
        print("----------------------------------------")

        repair_prompt = repair_agent.create_repair_prompt(current_analysis)
        repaired_code = llm_client.ask_llm(repair_prompt, mode="code")
        print("✓ Repair generated.\n")

        print("[File Writer]")
        file_writer.save_repaired_code(repaired_code, repaired_file)

        repair_execution = execution_agent.execute_code(repaired_file)

        if repair_execution["result"].returncode == 0:
            validation = validator_agent.validate_repair(
                current_analysis,
                repair_execution,
                repaired_code=repaired_code,
            )

            if validation["valid"]:
                print("✓ Validation passed\n")
                print("==================================================")
                print("              Repair Successful")
                print("==================================================")
                print(f"\nAttempts Used : {attempt + 1}/{max_attempts}")
                print(f"Repaired File : {repaired_file}\n")
                print("Program Output :")
                print(repair_execution["result"].stdout.strip())
                print("\n==================================================")

                report_writer.save_repair_report(
                    current_analysis,
                    attempt + 1,
                    repaired_file,
                    repair_execution["result"].stdout.strip(),
                )

                print("\n[Report Writer]")
                print("✓ repair_report.txt created.")
                return True

            print("✗ Validation failed")
            print(validation["reason"])

        print("✗ Repair failed.\n")
        current_analysis = analysis_agent.analyze_code(repair_execution, repaired_file)
        current_analysis["root_cause_analysis"] = root_cause

    return False
