def create_repair_prompt(analysis, user_hint: str = "", test_code: str = ""):
    print("→ Generating repair...")
    hint_section = (
        f"\nUser Requirement / Hint:\n{user_hint.strip()}\n"
        if user_hint and user_hint.strip()
        else ""
    )
    test_section = (
        f"\nValidation Tests that the repaired code MUST pass:\n{test_code.strip()}\n"
        if test_code and test_code.strip()
        else ""
    )

    return f"""
You are an expert Python code repair engine.

Your task is to repair the following Python program.

Original Python program:

{analysis["full_source_code"]}

The program produced:

Exception Type:
{analysis["exception_type"]}

Error Message:
{analysis["error_message"]}

Traceback:
{analysis["traceback"]}
{hint_section}{test_section}
Instructions:

1. Return the COMPLETE corrected Python program.
2. Preserve the original program structure, variable names, and logic as much as possible.
3. Fix ONLY the bug that caused the exception (and satisfy any Validation Tests / User Requirement if provided).
4. Produce VALID Python syntax only.
5. Never generate JavaScript, JSON, or any other language.
6. Never use markdown or ```python code fences.
7. Never explain your answer or add prose outside Python code.
8. If the code contains placeholders like __REDACTED_...__, preserve those exact placeholder strings untouched.
9. Do not invent external modules or unsafe system/file/network calls.
10. The repaired program must execute cleanly without raising unhandled exceptions.

Repair Guidelines:

For NameError:
- If an undefined variable is clearly a typo, replace it with the intended variable.
- If the intended variable cannot be inferred, define it safely when obvious.

For IndexError:
- Guard bounds or use a valid index while preserving intended output.

For KeyError:
- Access an existing key when obvious, or use dict.get() with an appropriate default.

For TypeError:
- Preserve the original operation and convert operands cleanly where appropriate.

For ValueError:
- Replace or validate invalid values while preserving the original intent.

For ZeroDivisionError:
- Guard against zero denominator (e.g., empty collection or 0 divisor) cleanly without breaking non-zero cases.

For ModuleNotFoundError:
- Replace clearly misspelled standard-library modules or remove unused invalid imports without inventing fake packages.

For ImportError:
- Import an existing function or object from the same module.

For AttributeError:
- Use an object or method that matches the intended operation cleanly.

For SyntaxError:
- Fix only the syntax error while preserving program logic.

Output ONLY the corrected Python source code.
"""
