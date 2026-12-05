import ast
from dataclasses import dataclass, field
from typing import List


BLOCKED_MODULES = {
    "subprocess",
    "socket",
    "ctypes",
    "multiprocessing",
    "shutil",
    "pty",
    "fcntl",
    "resource",
    "signal",
    "webbrowser",
    "http.server",
    "http.client",
    "urllib",
    "urllib.request",
    "requests",
    "httpx",
    "aiohttp",
    "ftplib",
    "smtplib",
    "telnetlib",
    "ssl",
    "importlib",
    "pickle",
    "marshal",
    "sqlite3",
    "pathlib",
}

BLOCKED_OS_ATTRS = {
    "system",
    "popen",
    "spawnl",
    "spawnle",
    "spawnlp",
    "spawnv",
    "spawnve",
    "execl",
    "execle",
    "execlp",
    "execv",
    "execve",
    "execvp",
    "fork",
    "kill",
    "environ",
    "getenv",
    "remove",
    "unlink",
    "rmdir",
    "rename",
    "chmod",
    "chown",
    "listdir",
    "scandir",
    "walk",
}

BLOCKED_BUILTINS = {
    "__import__",
    "eval",
    "exec",
    "compile",
    "open",
    "breakpoint",
    "input",
}


@dataclass
class SecurityScanResult:
    safe: bool
    violations: List[str] = field(default_factory=list)
    syntax_error: bool = False


def scan_code_safety(code: str) -> SecurityScanResult:
    """
    Static AST security scan to block unsafe system, network, filesystem,
    and dynamic code-execution constructs before running untrusted code.
    SyntaxErrors are permitted through so the repair pipeline can fix them,
    while still performing a lightweight string guard on invalid syntax.
    """
    if not code or not code.strip():
        return SecurityScanResult(safe=False, violations=["Empty code submission."])

    try:
        tree = ast.parse(code)
    except SyntaxError:
        # Allow broken Python syntax through to the repair pipeline,
        # but reject blatant dangerous module/call tokens even in unparseable code.
        violations = _fallback_text_scan(code)
        return SecurityScanResult(
            safe=len(violations) == 0,
            violations=violations,
            syntax_error=True,
        )

    violations: List[str] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if alias.name in BLOCKED_MODULES or root_mod in BLOCKED_MODULES:
                    violations.append(
                        f"Line {node.lineno}: Import of restricted module '{alias.name}' is blocked."
                    )

        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            root_mod = mod.split(".")[0]
            if mod in BLOCKED_MODULES or root_mod in BLOCKED_MODULES:
                violations.append(
                    f"Line {node.lineno}: Import from restricted module '{mod}' is blocked."
                )

        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in BLOCKED_BUILTINS:
                violations.append(
                    f"Line {node.lineno}: Call to restricted builtin '{node.func.id}()' is blocked."
                )
            elif isinstance(node.func, ast.Attribute):
                if (
                    isinstance(node.func.value, ast.Name)
                    and node.func.value.id in {"os", "sys"}
                    and node.func.attr in BLOCKED_OS_ATTRS
                ):
                    violations.append(
                        f"Line {node.lineno}: Access to '{node.func.value.id}.{node.func.attr}' is blocked."
                    )

        elif isinstance(node, ast.Attribute):
            if (
                isinstance(node.value, ast.Name)
                and node.value.id == "os"
                and node.attr in {"environ", "getenv"}
            ):
                violations.append(
                    f"Line {node.lineno}: Reading host environment ('os.{node.attr}') is blocked."
                )
            elif node.attr in {"__subclasses__", "__globals__", "__builtins__"}:
                violations.append(
                    f"Line {node.lineno}: Reflection attribute '{node.attr}' is blocked."
                )

    # Deduplicate while preserving order
    deduped = list(dict.fromkeys(violations))
    return SecurityScanResult(safe=len(deduped) == 0, violations=deduped)


def _fallback_text_scan(code: str) -> List[str]:
    dangerous_tokens = [
        "import subprocess",
        "from subprocess",
        "import socket",
        "import ctypes",
        "os.system",
        "os.environ",
        "__import__",
    ]
    found = []
    lowered = code.lower()
    for token in dangerous_tokens:
        if token in lowered:
            found.append(f"Restricted pattern '{token}' detected in unparsed code.")
    return found
