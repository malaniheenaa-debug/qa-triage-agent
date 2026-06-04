"""
Unit tests for the classifier — uses mocked Claude responses.
Run: pytest tests/
"""

import json
import pytest
from unittest.mock import patch, MagicMock
from app.agent.classifier import classify_failure


def _mock_claude_response(category: str, reason: str, severity: str, summary: str, team: str):
    response_text = json.dumps({
        "category": category,
        "reason": reason,
        "severity": severity,
        "summary": summary,
        "suggested_assignee_team": team
    })
    mock_msg = MagicMock()
    mock_msg.content = [MagicMock(text=response_text)]
    return mock_msg


@patch("app.agent.classifier.client")
def test_classifies_as_bug(mock_client):
    mock_client.messages.create.return_value = _mock_claude_response(
        "BUG", "Login API returns 500", "high", "Login fails with 500 error", "dev"
    )
    result = classify_failure(
        test_name="test_login_success",
        error_message="AssertionError: Expected 200 got 500",
        logs="POST /api/login → 500 Internal Server Error"
    )
    assert result["category"] == "BUG"
    assert result["severity"] == "high"


@patch("app.agent.classifier.client")
def test_classifies_as_script_issue(mock_client):
    mock_client.messages.create.return_value = _mock_claude_response(
        "SCRIPT_ISSUE", "Element locator is outdated", "medium", "Stale locator in checkout test", "qa"
    )
    result = classify_failure(
        test_name="test_checkout_button",
        error_message="NoSuchElementException: Unable to find #checkout-btn",
        logs="selenium.common.exceptions.NoSuchElementException"
    )
    assert result["category"] == "SCRIPT_ISSUE"


@patch("app.agent.classifier.client")
def test_classifies_as_data_issue(mock_client):
    mock_client.messages.create.return_value = _mock_claude_response(
        "DATA_ISSUE", "Test user does not exist in DB", "medium", "Missing test user data", "data"
    )
    result = classify_failure(
        test_name="test_user_profile_load",
        error_message="404 Not Found: User testuser@qa.com",
        logs="GET /api/users/testuser@qa.com → 404"
    )
    assert result["category"] == "DATA_ISSUE"
