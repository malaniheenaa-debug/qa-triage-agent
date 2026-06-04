"""
Integration-style test for the full triage flow — all external calls mocked.
"""

import pytest
from unittest.mock import patch, MagicMock
from app.agent.triage_agent import run_triage


@patch("app.agent.triage_agent.wait_for_build_result", return_value="SUCCESS")
@patch("app.agent.triage_agent.trigger_jenkins_build", return_value={"queue_url": "http://jenkins/queue/1", "job_name": "test-job"})
@patch("app.agent.triage_agent._wait_for_jira_status", return_value="PROJ-101")
@patch("app.agent.triage_agent.add_jira_comment", return_value=True)
@patch("app.agent.triage_agent.transition_jira_issue", return_value=True)
@patch("app.agent.triage_agent.create_jira_bug", return_value={"issue_key": "PROJ-101", "issue_url": "http://jira/PROJ-101"})
@patch("app.agent.triage_agent.classify_failure", return_value={
    "category": "BUG", "reason": "API is broken", "severity": "high",
    "summary": "Login API returns 500", "suggested_assignee_team": "dev"
})
def test_bug_flow_resolves(mock_classify, mock_create, mock_transition, mock_comment,
                            mock_wait_jira, mock_trigger, mock_build):
    result = run_triage(
        test_name="test_login",
        job_name="smoke-tests",
        error_message="500 error",
        logs="server error logs"
    )
    assert result["status"] == "resolved"
    assert result["issue_key"] == "PROJ-101"
    assert result["build_result"] == "SUCCESS"


@patch("app.agent.triage_agent.classify_failure", return_value={
    "category": "SCRIPT_ISSUE", "reason": "Bad locator", "severity": "medium",
    "summary": "Stale element", "suggested_assignee_team": "qa"
})
def test_script_issue_no_jira(mock_classify):
    result = run_triage(
        test_name="test_checkout",
        job_name="regression-suite",
        error_message="NoSuchElementException",
        logs="selenium error"
    )
    assert result["status"] == "notified"
    assert result["category"] == "SCRIPT_ISSUE"
