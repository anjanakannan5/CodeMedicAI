import os
import tempfile

import pytest

# Use an isolated temporary DB for API tests
_TMP_DB = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_TMP_DB.close()
os.environ["CODEMEDIC_DB_PATH"] = _TMP_DB.name

import api  # noqa: E402
import database.database as database  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db_and_limits():
    database.create_database()
    database.clear_history()
    api._rate_buckets.clear()
    yield


def test_health_and_samples():
    client = api.app.test_client()
    res = client.get("/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ok"
    assert data["confidential_default"] is True

    samples = client.get("/samples")
    assert samples.status_code == 200
    assert len(samples.get_json()["samples"]) >= 3


def test_diagnose_blocks_unsafe_code():
    client = api.app.test_client()
    res = client.post("/diagnose", json={"code": "import subprocess\nsubprocess.run(['whoami'])"})
    assert res.status_code == 400
    data = res.get_json()
    assert data["status"] == "blocked"
    assert data["security_violations"]


def test_diagnose_confidential_mode_redacts_secrets_and_retains_nothing(monkeypatch):
    seen_prompts = []

    def fake_ask_llm(prompt, mode="code"):
        seen_prompts.append(prompt)
        if mode == "text":
            return "Root Cause:\nEmpty list division.\n\nExplanation:\nlen(nums) is 0.\n\nSuggested Fix:\nGuard empty list."
        return (
            'API_KEY = "__REDACTED_OPENAI_KEY_1__"\n'
            "def avg(nums):\n"
            "    return sum(nums) / len(nums) if nums else 0\n"
            "print(avg([]))\n"
        )

    monkeypatch.setattr(api.llm_client, "ask_llm", fake_ask_llm)
    client = api.app.test_client()

    secret = "sk-proj-999988887777666655554444"
    buggy_code = (
        f'API_KEY = "{secret}"\n'
        "def avg(nums):\n"
        "    return sum(nums) / len(nums)\n"
        "print(avg([]))\n"
    )

    res = client.post(
        "/diagnose",
        json={
            "code": buggy_code,
            "confidential_mode": True,
            "redact_secrets": True,
        },
    )
    assert res.status_code == 200
    data = res.get_json()

    assert data["repaired"] is True
    # Secrets never reached the LLM prompts
    assert all(secret not in p for p in seen_prompts)
    # Secrets were restored locally in the returned repaired code
    assert secret in data["repaired_code"]
    assert data["privacy_report"]["secrets_redacted"] >= 1
    assert data["privacy_report"]["zero_retention"] is True

    # Zero-retention mode: nothing stored in history
    hist = client.get("/history").get_json()["items"]
    assert hist == []


def test_diagnose_non_confidential_stores_redacted_history_and_deletes(monkeypatch):
    def fake_ask_llm(prompt, mode="code"):
        if mode == "text":
            return "Root Cause:\nDivision by zero."
        return "def f():\n    return 1\nprint(f())\n"

    monkeypatch.setattr(api.llm_client, "ask_llm", fake_ask_llm)
    client = api.app.test_client()

    res = client.post(
        "/diagnose",
        json={
            "code": "def f():\n    return 1 / 0\nprint(f())\n",
            "confidential_mode": False,
        },
    )
    assert res.status_code == 200
    assert res.get_json()["repaired"] is True

    hist = client.get("/history").get_json()["items"]
    assert len(hist) == 1

    del_res = client.delete("/history")
    assert del_res.status_code == 200
    assert client.get("/history").get_json()["items"] == []
