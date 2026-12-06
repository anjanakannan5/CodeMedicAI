import json
import os
import re
from typing import Any, Dict

import httpx

try:
    import ollama
except ImportError:
    ollama = None


DEFAULT_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").strip().lower()
DEFAULT_TIMEOUT = float(os.getenv("LLM_TIMEOUT_SECONDS", "45"))


def get_llm_status() -> Dict[str, Any]:
    """Return active LLM provider info and whether data stays local (zero-egress)."""
    provider = os.getenv("LLM_PROVIDER", DEFAULT_PROVIDER).strip().lower()
    model = _resolve_model(provider)
    local_egress_free = provider == "ollama"
    return {
        "provider": provider,
        "model": model,
        "zero_egress": local_egress_free,
        "privacy_label": "Local Zero-Egress (Ollama)" if local_egress_free else f"Cloud API ({provider}) + Secret Redaction",
    }


def _resolve_model(provider: str) -> str:
    override = os.getenv("LLM_MODEL", "").strip()
    if override:
        return override
    if provider == "gemini":
        return "gemini-2.5-flash"
    if provider == "groq":
        return "llama-3.3-70b-versatile"
    if provider in ("openai", "openai_compatible"):
        return "gpt-4o-mini"
    return "qwen2.5-coder:1.5b"


def ask_llm(prompt: str, mode: str = "code") -> str:
    """
    Send a prompt to the configured LLM provider.
    mode='code' extracts clean Python source; mode='text' preserves prose explanations.
    """
    provider = os.getenv("LLM_PROVIDER", DEFAULT_PROVIDER).strip().lower()
    model = _resolve_model(provider)

    if provider == "ollama":
        raw = _call_ollama(prompt, model)
    elif provider == "gemini":
        raw = _call_gemini(prompt, model)
    elif provider in ("openai", "groq", "openai_compatible"):
        raw = _call_openai_compatible(prompt, model, provider)
    else:
        raise ValueError(f"Unsupported LLM_PROVIDER: {provider}")

    if mode == "text":
        return raw.strip()
    return clean_llm_response(raw)


def _call_ollama(prompt: str, model: str, max_tokens: int = 320) -> str:
    base_url = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    options = {"temperature": 0.1, "num_predict": max_tokens}
    if ollama is not None and base_url == "http://127.0.0.1:11434":
        response = ollama.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            options=options,
            keep_alive="10m",
        )
        return response["message"]["content"]

    with httpx.Client(timeout=DEFAULT_TIMEOUT) as client:
        resp = client.post(
            f"{base_url}/api/chat",
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "options": options,
                "keep_alive": "10m",
                "stream": False,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return data["message"]["content"]


def _call_gemini(prompt: str, model: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    with httpx.Client(timeout=DEFAULT_TIMEOUT) as client:
        resp = client.post(
            url,
            params={"key": api_key},
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.1},
            },
        )
        resp.raise_for_status()
        data = resp.json()
        candidates = data.get("candidates", [])
        if not candidates:
            raise RuntimeError("Gemini returned no candidates.")
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(part.get("text", "") for part in parts)


def _call_openai_compatible(prompt: str, model: str, provider: str) -> str:
    if provider == "groq":
        api_key = os.getenv("GROQ_API_KEY", "").strip()
        default_base = "https://api.groq.com/openai/v1"
    else:
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        default_base = "https://api.openai.com/v1"

    base_url = os.getenv("LLM_BASE_URL", default_base).rstrip("/")
    if not api_key and provider != "openai_compatible":
        raise RuntimeError(f"API key for provider '{provider}' is not configured.")

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    with httpx.Client(timeout=DEFAULT_TIMEOUT) as client:
        resp = client.post(
            f"{base_url}/chat/completions",
            headers=headers,
            json={
                "model": model,
                "temperature": 0.1,
                "messages": [{"role": "user", "content": prompt}],
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]


def clean_llm_response(response: Any) -> str:
    """Extract pure Python code from raw LLM output or Ollama response dict."""
    if isinstance(response, dict):
        text = response.get("message", {}).get("content", "").strip()
    else:
        text = str(response or "").strip()

    # Case 1: JSON response
    try:
        data = json.loads(text)
        if isinstance(data, dict) and "code" in data:
            return str(data["code"]).strip()
    except (json.JSONDecodeError, TypeError):
        pass

    # Case 2: Markdown code block
    match = re.search(r"```(?:python|py)?\s*\n(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()

    # Case 3: Strip common conversational prefixes
    lines = text.splitlines()
    cleaned = []
    started = False
    prefixes = (
        "Here's",
        "Here is",
        "The corrected",
        "Corrected",
        "Explanation",
        "This revised",
        "Sure,",
    )

    for line in lines:
        stripped = line.rstrip()
        if any(stripped.startswith(p) for p in prefixes) or stripped.strip().lower() == "python":
            continue
        if stripped.strip():
            started = True
        if started:
            cleaned.append(stripped)

    return "\n".join(cleaned).strip()
