import os
from agents import analysis_agent, execution_agent, validator_agent


def test_isolated_execution_strips_host_env():
    os.environ["CODEMEDIC_TEST_SECRET"] = "top_secret_value"
    try:
        # Even if os is imported without AST scanner, env vars are stripped
        code = "import os\nprint(os.getenv('CODEMEDIC_TEST_SECRET', 'MISSING'))"
        exec_report = execution_agent.execute_code_isolated(code)
        assert exec_report["result"].returncode == 0
        assert exec_report["result"].stdout.strip() == "MISSING"
    finally:
        os.environ.pop("CODEMEDIC_TEST_SECRET", None)


def test_isolated_execution_timeout():
    code = "while True:\n    pass\n"
    exec_report = execution_agent.execute_code_isolated(code, timeout=1)
    assert exec_report["result"].timed_out is True
    assert exec_report["result"].returncode == 124


def test_analysis_extracts_deepest_frame():
    code = "def inner():\n    return 1 / 0\n\ndef outer():\n    return inner()\n\nouter()\n"
    exec_report = execution_agent.execute_code_isolated(code)
    analysis = analysis_agent.analyze_code(exec_report, "snippet.py", code_override=code)
    assert analysis["status"] == "failed"
    assert analysis["exception_type"] == "ZeroDivisionError"
    assert analysis["line_number"] == "2"
    assert "1 / 0" in analysis["source_code"]


def test_validator_checks_user_tests():
    original = {"full_source_code": "def avg(nums):\n    return sum(nums) / len(nums)\n"}
    repaired_bad = "def avg(nums):\n    return 999\n"
    exec_report = execution_agent.execute_code_isolated(repaired_bad)
    validation = validator_agent.validate_repair(
        original,
        exec_report,
        repaired_code=repaired_bad,
        test_code="assert avg([10, 20]) == 15",
    )
    assert validation["valid"] is False
    assert "Validation tests failed" in validation["reason"]

    repaired_good = "def avg(nums):\n    return sum(nums) / len(nums) if nums else 0\n"
    exec_good = execution_agent.execute_code_isolated(repaired_good)
    validation_good = validator_agent.validate_repair(
        original,
        exec_good,
        repaired_code=repaired_good,
        test_code="assert avg([10, 20]) == 15\nassert avg([]) == 0",
    )
    assert validation_good["valid"] is True


def test_validator_rejects_unrelated_rewrite_on_short_snippet():
    original = {"full_source_code": "print(a)\n"}
    unrelated = (
        "def calculate_average(numbers):\n"
        "    if not numbers:\n"
        "        return 0\n"
        "    return sum(numbers) / len(numbers)\n"
        "print(calculate_average([]))\n"
    )
    exec_report = execution_agent.execute_code_isolated(unrelated)
    validation = validator_agent.validate_repair(
        original,
        exec_report,
        repaired_code=unrelated,
        test_code="",
    )
    assert validation["valid"] is False
    assert "drifted" in validation["reason"].lower()
