from security.ast_scanner import scan_code_safety
from security.secret_scrubber import restore_secrets, scrub_secrets


def test_scrub_and_restore_secrets():
    code = (
        'API_KEY = "sk-proj-1234567890abcdefghijklmnop"\n'
        'db = "postgresql://admin:supersecret@db.internal:5432/prod"\n'
        'password = "my_secret_password_123"\n'
        'print("ok")\n'
    )
    res = scrub_secrets(code)

    assert "sk-proj-1234567890abcdefghijklmnop" not in res.sanitized_code
    assert "supersecret" not in res.sanitized_code
    assert "my_secret_password_123" not in res.sanitized_code
    assert len(res.findings) == 3

    restored = restore_secrets(res.sanitized_code, res.secrets_map)
    assert restored == code


def test_ast_scanner_blocks_dangerous_code():
    unsafe_samples = [
        "import subprocess\nsubprocess.run(['ls'])",
        "import os\nprint(os.environ)",
        "import socket\nsocket.socket()",
        "eval('1+1')",
        "open('/etc/passwd').read()",
    ]
    for sample in unsafe_samples:
        scan = scan_code_safety(sample)
        assert not scan.safe
        assert len(scan.violations) > 0


def test_ast_scanner_allows_safe_code_and_syntax_errors():
    safe_code = "import math\ndef area(r):\n    return math.pi * r * r\nprint(area(2))"
    assert scan_code_safety(safe_code).safe

    syntax_bug = "def broken(x)\n    return x + 1\n"
    scan = scan_code_safety(syntax_bug)
    assert scan.safe
    assert scan.syntax_error
