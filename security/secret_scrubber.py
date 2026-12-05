import re
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class RedactionResult:
    sanitized_code: str
    secrets_map: Dict[str, str]
    findings: List[Dict[str, str]]


# Ordered from most specific to most general so specific provider tokens
# keep descriptive labels before generic assignment patterns match.
SECRET_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("PRIVATE_KEY", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----[\s\S]*?-----END (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("AWS_ACCESS_KEY", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GITHUB_TOKEN", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{20,}\b")),
    ("GOOGLE_API_KEY", re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b")),
    ("OPENAI_KEY", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9\-_]{20,}\b")),
    ("SLACK_TOKEN", re.compile(r"\bxox[baprs]-[0-9A-Za-z\-]{10,}\b")),
    ("STRIPE_KEY", re.compile(r"\b(?:sk|pk|rk)_(?:live|test)_[0-9A-Za-z]{16,}\b")),
    ("JWT_TOKEN", re.compile(r"\beyJ[A-Za-z0-9\-_]{10,}\.[A-Za-z0-9\-_]{10,}\.[A-Za-z0-9\-_]{10,}\b")),
    ("DATABASE_URL", re.compile(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^\s'\"`]+")),
    ("BEARER_TOKEN", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*")),
    ("EMAIL_ADDRESS", re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")),
]

# Variable assignments like: api_key = "..." or PASSWORD = '...'
ASSIGNMENT_PATTERN = re.compile(
    r"""(?i)\b([a-z0-9_]*(?:api_key|apikey|secret|password|passwd|pwd|token|auth_key|access_key|private_key|client_secret|db_pass)[a-z0-9_]*)\s*=\s*(['"])([^'"\n]{4,})\2"""
)


def scrub_secrets(code: str) -> RedactionResult:
    """
    Detect and replace secrets/credentials in Python source code with deterministic
    placeholders before sending code to an LLM or persisting logs.
    """
    if not code:
        return RedactionResult(sanitized_code=code, secrets_map={}, findings=[])

    secrets_map: Dict[str, str] = {}
    findings: List[Dict[str, str]] = []
    reverse_map: Dict[str, str] = {}
    counter = 1

    def _register(label: str, raw_value: str) -> str:
        nonlocal counter
        if raw_value in reverse_map:
            return reverse_map[raw_value]
        placeholder = f"__REDACTED_{label}_{counter}__"
        counter += 1
        secrets_map[placeholder] = raw_value
        reverse_map[raw_value] = placeholder
        findings.append({
            "type": label,
            "placeholder": placeholder,
            "masked_preview": _mask_preview(raw_value),
        })
        return placeholder

    sanitized = code

    # 1. Explicit pattern matches
    for label, pattern in SECRET_PATTERNS:
        def _replace(match: re.Match, lbl: str = label) -> str:
            return _register(lbl, match.group(0))

        sanitized = pattern.sub(_replace, sanitized)

    # 2. Sensitive variable assignments (replace only the secret literal inside quotes)
    def _replace_assignment(match: re.Match) -> str:
        var_name = match.group(1)
        quote = match.group(2)
        secret_val = match.group(3)
        if secret_val.startswith("__REDACTED_"):
            return match.group(0)
        placeholder = _register("CREDENTIAL", secret_val)
        return f"{var_name} = {quote}{placeholder}{quote}"

    sanitized = ASSIGNMENT_PATTERN.sub(_replace_assignment, sanitized)

    return RedactionResult(
        sanitized_code=sanitized,
        secrets_map=secrets_map,
        findings=findings,
    )


def restore_secrets(code: str, secrets_map: Dict[str, str]) -> str:
    """Restore locally redacted placeholders back into repaired code."""
    if not code or not secrets_map:
        return code
    restored = code
    for placeholder, original in secrets_map.items():
        restored = restored.replace(placeholder, original)
    return restored


def _mask_preview(value: str) -> str:
    if len(value) <= 6:
        return "*" * len(value)
    return f"{value[:3]}***{value[-2:]}"
