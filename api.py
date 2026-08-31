from flask import Flask, request, jsonify
from flask_cors import CORS
import database.database as database
import agents.execution_agent as execution_agent
import agents.analysis_agent as analysis_agent
import agents.root_cause_agent as root_cause_agent
import agents.repair_loop_agent as repair_loop_agent
import llm_client
import os

app = Flask(__name__)
CORS(app)

database.create_database()

USER_FILE = "sandbox/user_code.py"
REPAIRED_FILE = "sandbox/repaired_user_code.py"
MAX_ATTEMPTS = 2


@app.route("/api/repair", methods=["POST"])
def repair_code():
    try:
        data = request.get_json()
        user_code = data.get("code", "")

        if not user_code.strip():
            return jsonify({
                "success": False,
                "message": "Please enter Python code."
            }), 400

        # Save code received from React
        with open(USER_FILE, "w", encoding="utf-8") as file:
            file.write(user_code)

        # Run Execution Agent
        execution_report = execution_agent.execute_code(USER_FILE)

        # Analyze result
        analysis = analysis_agent.analyze_code(
            execution_report,
            USER_FILE
        )

        # If code executed successfully
        if analysis["status"] == "success":
            return jsonify({
                "success": True,
                "status": "success",
                "message": "Program executed successfully. No repair required.",
                "output": analysis.get("output", ""),
                "error": None,
                "root_cause": None,
                "repaired_code": user_code
            })

        # Save error
        database.save_error(analysis)

        # Root Cause Agent
        try:
            prompt = root_cause_agent.create_prompt(analysis)

            root_cause = llm_client.ask_llm(prompt)

            analysis["root_cause_analysis"] = root_cause

        except Exception as e:
            root_cause = f"Could not generate AI explanation: {str(e)}"
            analysis["root_cause_analysis"] = root_cause

        # Repair Agent
        success = repair_loop_agent.repair_program(
            analysis,
            REPAIRED_FILE,
            MAX_ATTEMPTS
        )

        # Read repaired code if created
        repaired_code = ""

        if os.path.exists(REPAIRED_FILE):
            with open(REPAIRED_FILE, "r", encoding="utf-8") as file:
                repaired_code = file.read()

        return jsonify({
            "success": success,
            "status": "repaired" if success else "failed",
            "message": (
                "Code successfully repaired and validated."
                if success
                else "Automatic repair failed."
            ),
            "output": "",
            "error": {
                "exception": analysis.get("exception_type"),
                "message": analysis.get("error_message"),
                "line": analysis.get("line_number")
            },
            "root_cause": root_cause,
            "repaired_code": repaired_code
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "status": "error",
            "message": str(e)
        }), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)