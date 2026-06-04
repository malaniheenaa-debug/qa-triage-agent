"""
FastAPI webhook receiver.
Jenkins calls this endpoint after every failed build via Post-Build Actions → HTTP Request plugin.
"""

import threading
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel
from app.agent.triage_agent import run_triage
from app.tools.jenkins_tools import get_last_failed_build_log

app = FastAPI(title="QA Triage Agent")


class JenkinsBuildPayload(BaseModel):
    job_name: str
    test_name: str
    error_message: str
    build_number: int = None
    jenkins_params: dict = None


@app.post("/webhook/jenkins-failure")
async def jenkins_failure_webhook(payload: JenkinsBuildPayload):
    """
    Endpoint Jenkins calls when a build fails.
    Kicks off triage in a background thread so webhook returns immediately.
    """
    # Fetch the console log for context
    try:
        logs = get_last_failed_build_log(payload.job_name)
    except Exception as e:
        logs = f"Could not fetch logs: {str(e)}"

    def run_in_background():
        try:
            result = run_triage(
                test_name=payload.test_name,
                job_name=payload.job_name,
                error_message=payload.error_message,
                logs=logs,
                jenkins_params=payload.jenkins_params
            )
            print(f"[Triage Complete] {result}")
        except Exception as ex:
            print(f"[Triage ERROR] {ex}")

    thread = threading.Thread(target=run_in_background, daemon=True)
    thread.start()

    return {
        "status": "accepted",
        "message": f"Triage started for job '{payload.job_name}', test '{payload.test_name}'"
    }


@app.get("/health")
def health():
    return {"status": "ok"}
