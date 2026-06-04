import time
import logging
from app.agent.classifier import classify_failure
from app.tools.jira_tools import (
    create_jira_bug,
    get_jira_issue_status,
    transition_jira_issue,
    add_jira_comment
)
from app.tools.jenkins_tools import trigger_jenkins_build, wait_for_build_result
from app.config.settings import JIRA_POLL_INTERVAL

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


def run_triage(
    test_name: str,
    job_name: str,
    error_message: str,
    logs: str,
    jenkins_params: dict = None
):
    """
    Full triage flow:
    1. Classify failure
    2. Route: BUG → Jira | SCRIPT_ISSUE → notify | DATA_ISSUE → notify
    3. If BUG: poll Jira for QA Ready → rerun Jenkins → resolve or reopen
    """

    log.info(f"=== Triage started for test: {test_name} ===")

    # ─── STEP 1: Classify ───────────────────────────────────────────────────
    log.info("Classifying failure with Claude...")
    classification = classify_failure(test_name, error_message, logs)
    category = classification["category"]
    log.info(f"Classification result: {classification}")

    # ─── STEP 2: Route ──────────────────────────────────────────────────────

    if category == "SCRIPT_ISSUE":
        log.warning(f"SCRIPT ISSUE detected for '{test_name}'. Notifying QA team.")
        _notify_team(
            team="QA",
            test_name=test_name,
            reason=classification["reason"],
            category=category
        )
        return {"status": "notified", "category": category, "reason": classification["reason"]}

    if category == "DATA_ISSUE":
        log.warning(f"DATA ISSUE detected for '{test_name}'. Notifying Data team.")
        _notify_team(
            team="Data",
            test_name=test_name,
            reason=classification["reason"],
            category=category
        )
        return {"status": "notified", "category": category, "reason": classification["reason"]}

    # ─── STEP 3: BUG → Raise Jira ───────────────────────────────────────────
    if category == "BUG":
        log.info("BUG detected. Raising Jira issue...")
        jira_result = create_jira_bug(
            summary=classification["summary"],
            description=f"{classification['reason']}\n\nError: {error_message}\n\nLogs:\n{logs[-500:]}",
            severity=classification["severity"],
            test_name=test_name
        )
        issue_key = jira_result["issue_key"]
        log.info(f"Jira bug created: {issue_key} — {jira_result['issue_url']}")

        add_jira_comment(
            issue_key,
            f"Auto-raised by QA Triage Agent.\nFailed Test: {test_name}\nJenkins Job: {job_name}"
        )

        # ─── STEP 4: Poll Jira until QA Ready ───────────────────────────────
        log.info(f"Polling Jira for '{issue_key}' to reach 'QA Ready'...")
        issue_key = _wait_for_jira_status(issue_key, target_status="QA Ready")

        # ─── STEP 5: Rerun Jenkins ───────────────────────────────────────────
        log.info(f"QA Ready reached. Triggering Jenkins job: {job_name}")
        add_jira_comment(issue_key, f"QA Agent triggering Jenkins rerun: {job_name}")

        trigger_result = trigger_jenkins_build(job_name, jenkins_params)
        queue_url = trigger_result["queue_url"]

        log.info(f"Jenkins build queued. Waiting for result...")
        build_result = wait_for_build_result(job_name, queue_url)
        log.info(f"Jenkins build result: {build_result}")

        # ─── STEP 6: Resolve or Reopen ───────────────────────────────────────
        if build_result == "SUCCESS":
            transition_jira_issue(issue_key, "Resolved")
            add_jira_comment(
                issue_key,
                f"Auto-verified by QA Agent ✅\nJenkins job '{job_name}' passed after fix.\nIssue marked Resolved."
            )
            log.info(f"Issue {issue_key} resolved. Test passing.")
            return {"status": "resolved", "issue_key": issue_key, "build_result": build_result}
        else:
            transition_jira_issue(issue_key, "Reopen")
            add_jira_comment(
                issue_key,
                f"QA Agent rerun FAILED ❌\nJenkins job '{job_name}' result: {build_result}\nIssue reopened for further investigation."
            )
            log.warning(f"Issue {issue_key} reopened. Build still failing.")
            return {"status": "reopened", "issue_key": issue_key, "build_result": build_result}


def _wait_for_jira_status(issue_key: str, target_status: str, timeout_hours: int = 48) -> str:
    """Poll Jira until the issue reaches the target status."""
    deadline = time.time() + (timeout_hours * 3600)
    while time.time() < deadline:
        current = get_jira_issue_status(issue_key)
        log.info(f"{issue_key} current status: '{current}' | waiting for: '{target_status}'")
        if current.lower() == target_status.lower():
            return issue_key
        time.sleep(JIRA_POLL_INTERVAL)
    raise TimeoutError(f"{issue_key} did not reach '{target_status}' within {timeout_hours} hours")


def _notify_team(team: str, test_name: str, reason: str, category: str):
    """
    Placeholder for Slack/email notification.
    Replace with actual Slack webhook or email integration.
    """
    log.info(
        f"[NOTIFY → {team} Team] "
        f"Test: '{test_name}' | Category: {category} | Reason: {reason}"
    )
    # TODO: integrate Slack webhook
    # requests.post(SLACK_WEBHOOK_URL, json={"text": f"..."})
