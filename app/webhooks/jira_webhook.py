"""
Optional: Jira Automation webhook receiver.
Use this if you prefer event-driven (Jira notifies agent) over polling.

In Jira Automation:
  Trigger: Issue transitioned → QA Ready
  Action: Send webhook POST to http://your-server/webhook/jira-qa-ready
"""

import threading
from fastapi import APIRouter
from pydantic import BaseModel
from app.tools.jenkins_tools import trigger_jenkins_build, wait_for_build_result
from app.tools.jira_tools import transition_jira_issue, add_jira_comment

router = APIRouter()


class JiraWebhookPayload(BaseModel):
    issue_key: str
    job_name: str
    jenkins_params: dict = None


@router.post("/webhook/jira-qa-ready")
async def jira_qa_ready(payload: JiraWebhookPayload):
    """
    Triggered by Jira Automation when an issue moves to 'QA Ready'.
    Reruns Jenkins and resolves or reopens the Jira issue.
    """

    def rerun_and_verify():
        try:
            add_jira_comment(
                payload.issue_key,
                f"QA Agent triggered rerun: Jenkins job '{payload.job_name}'"
            )
            trigger_result = trigger_jenkins_build(payload.job_name, payload.jenkins_params)
            build_result = wait_for_build_result(payload.job_name, trigger_result["queue_url"])

            if build_result == "SUCCESS":
                transition_jira_issue(payload.issue_key, "Resolved")
                add_jira_comment(
                    payload.issue_key,
                    f"Auto-verified ✅ Jenkins job '{payload.job_name}' passed. Issue Resolved."
                )
            else:
                transition_jira_issue(payload.issue_key, "Reopen")
                add_jira_comment(
                    payload.issue_key,
                    f"Rerun FAILED ❌ Jenkins result: {build_result}. Issue Reopened."
                )
        except Exception as e:
            add_jira_comment(payload.issue_key, f"QA Agent error during rerun: {str(e)}")

    threading.Thread(target=rerun_and_verify, daemon=True).start()
    return {"status": "accepted", "issue_key": payload.issue_key}
