EXCEPTION_RULES = {
    "NameError": "Replace the undefined name with the intended variable, or define it cleanly on a prior line if missing. Keep all original print/return statements.",
    "IndexError": "Guard list/sequence bounds or handle shorter sequences safely while keeping original behavior.",
    "KeyError": "Use dict.get() with a sensible default or access the existing key while preserving structure.",
    "TypeError": "Convert or guard operand types cleanly while preserving the intended operation.",
    "ValueError": "Validate or replace the invalid input value cleanly while preserving program intent.",
    "ZeroDivisionError": "Guard against a zero divisor or empty collection cleanly while keeping non-zero behavior intact.",
    "ModuleNotFoundError": "Fix misspelled standard-library module names or remove unused invalid imports without inventing fake packages.",
    "ImportError": "Import an existing symbol from the module or fix the misspelled import name.",
    "AttributeError": "Use the valid method/attribute for the object's type without deleting the intended call.",
    "SyntaxError": "Fix only the Python syntax error while keeping the exact same logic.",
}


def create_repair_prompt(analysis, user_hint: str = "", test_code: str = ""):
    print("→ Generating repair...")
    exc_type = analysis.get("exception_type", "")
    specific_rule = EXCEPTION_RULES.get(
        exc_type,
        "Fix the root exception minimally while preserving the exact program intent.",
    )
    hint_section = f"\nUser Requirement: {user_hint.strip()}" if user_hint and user_hint.strip() else ""
    test_section = f"\nMust Pass Tests:\n{test_code.strip()}" if test_code and test_code.strip() else ""

    return f"""Fix the bug in this Python code. Output ONLY valid Python code with NO markdown fences, NO comments, and NO explanations.

Original code:
{analysis["full_source_code"]}

Error: {exc_type}: {analysis["error_message"]} (line {analysis.get("line_number")})
Guideline: {specific_rule}{hint_section}{test_section}

Strict rules:
- Preserve the user's exact intent, variable names, and structure.
- Make the smallest possible edit to fix the error; never rewrite into an unrelated program.
- Preserve any __REDACTED_...__ placeholders untouched.
- Never use unsafe modules (subprocess, socket, os.system, eval, exec, open).

Output ONLY the fixed Python code:"""
