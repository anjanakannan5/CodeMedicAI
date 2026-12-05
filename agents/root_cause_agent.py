def create_prompt(analysis, user_hint: str = ""):
    print("[Root Cause Agent]")
    print("→ Requesting explanation...")
    hint_block = f"\nUser Context / Hint:\n{user_hint.strip()}\n" if user_hint and user_hint.strip() else ""
    prompt = f"""
You are an expert Python debugging assistant.

Analyze the following Python error concisely and accurately.

Exception Type:
{analysis["exception_type"]}

Error Message:
{analysis["error_message"]}

File Name:
{analysis["file_name"]}

Line Number:
{analysis["line_number"]}

Failing Line:
{analysis["source_code"]}

Full Traceback:
{analysis.get("traceback", "")}
{hint_block}
Return ONLY the following sections:

Root Cause:
(Describe the actual reason for the error.)

Explanation:
(Explain why Python raised this exception.)

Suggested Fix:
(Explain how the code should be changed. Do not rewrite the full program.)
"""
    return prompt
