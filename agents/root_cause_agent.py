def create_prompt(analysis, user_hint: str = ""):
    print("[Root Cause Agent]")
    print("→ Requesting explanation...")
    hint_block = f"\nUser Hint: {user_hint.strip()}" if user_hint and user_hint.strip() else ""
    return f"""Explain this Python error concisely (max 2 sentences per section).

Exception: {analysis["exception_type"]}: {analysis["error_message"]}
Line {analysis["line_number"]}: {analysis["source_code"]}
{hint_block}
Code:
{analysis.get("full_source_code", "")}

Format strictly as:
Root Cause: <one sentence>
Explanation: <one or two sentences>
Suggested Fix: <one sentence>"""
