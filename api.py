from flask import Flask, request, jsonify
from flask_cors import CORS

import os

import agents.execution_agent as execution_agent
import agents.analysis_agent as analysis_agent
import agents.root_cause_agent as root_cause_agent
import agents.repair_loop_agent as repair_loop_agent

import database.database as database
import llm_client


app = Flask(__name__)

CORS(app)


USER_FILE = "sandbox/user_code.py"
REPAIRED_FILE = "sandbox/repaired_user_code.py"
MAX_ATTEMPTS = 2


database.create_database()


@app.route("/diagnose", methods=["POST"])
def diagnose():

    data = request.get_json()

    if not data or "code" not in data:
        return jsonify({
            "status": "error",
            "message": "No code was provided"
        }), 400


    code = data["code"]


    # Save React code input into the sandbox
    with open(USER_FILE, "w", encoding="utf-8") as file:
        file.write(code)


    # Step 1: Execute code
    execution_report = execution_agent.execute_code(USER_FILE)


    # Step 2: Analyze result
    analysis = analysis_agent.analyze_code(
        execution_report,
        USER_FILE
    )


    # If successful
    if analysis["status"] == "success":

        return jsonify({
            "status": "success",
            "message": "Program executed successfully",
            "output": analysis.get("output", "")
        })


    # Step 3: Save error
    database.save_error(analysis)


    # Step 4: Root cause analysis using LLM
    root_cause = ""

    try:

        prompt = root_cause_agent.create_prompt(analysis)

        root_cause = llm_client.ask_llm(prompt)

    except Exception as e:

        root_cause = f"LLM analysis failed: {str(e)}"


    # Step 5: Repair
    success = repair_loop_agent.repair_program(
        analysis,
        REPAIRED_FILE,
        MAX_ATTEMPTS
    )


    # Read repaired code
    repaired_code = ""

    if success and os.path.exists(REPAIRED_FILE):

        with open(REPAIRED_FILE, "r", encoding="utf-8") as file:
            repaired_code = file.read()


    return jsonify({

        "status": analysis.get("status"),

        "error_type": analysis.get(
            "exception_type",
            analysis.get("error_type", "")
        ),

        "error_message": analysis.get(
            "error_message",
            ""
        ),

        "root_cause": root_cause,

        "repaired": success,

        "repaired_code": repaired_code

    })


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )