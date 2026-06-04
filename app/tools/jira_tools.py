import requests
from requests.auth import HTTPBasicAuth
from app.config.settings import JIRA_URL, JIRA_EMAIL, JIRA_API_TOKEN, JIRA_PROJECT_KEY

AUTH = HTTPBasicAuth(JIRA_EMAIL, JIRA_API_TOKEN)
HEADERS = {"Accept": "application/json", "Content-Type": "application/json"}


def create_jira_bug(summary: str, description: str, severity: str, test_name: str) -> dict:
    """Create a bug in Jira and return the issue key and URL."""
    priority_map = {"critical": "Highest", "high": "High", "medium": "Medium", "low": "Low"}
    priority = priority_map.get(severity.lower(), "Medium")

    payload = {
        "fields": {
            "project": {"key": JIRA_PROJECT_KEY},
            "summary": f"[AUTO-BUG] {summary}",
            "description": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": description}]
                    },
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": f"Failed Test: {test_name}"}]
                    }
                ]
            },
            "issuetype": {"name": "Bug"},
            "priority": {"name": priority},
            "labels": ["auto-raised", "qa-agent"]
        }
    }

    response = requests.post(
        f"{JIRA_URL}/rest/api/3/issue",
        json=payload,
        headers=HEADERS,
        auth=AUTH
    )
    response.raise_for_status()
    data = response.json()
    return {
        "issue_key": data["key"],
        "issue_url": f"{JIRA_URL}/browse/{data['key']}"
    }


def get_jira_issue_status(issue_key: str) -> str:
    """Return the current status name of a Jira issue."""
    response = requests.get(
        f"{JIRA_URL}/rest/api/3/issue/{issue_key}?fields=status",
        headers=HEADERS,
        auth=AUTH
    )
    response.raise_for_status()
    return response.json()["fields"]["status"]["name"]


def transition_jira_issue(issue_key: str, target_status: str) -> bool:
    """Transition a Jira issue to the target status by name."""
    transitions_resp = requests.get(
        f"{JIRA_URL}/rest/api/3/issue/{issue_key}/transitions",
        headers=HEADERS,
        auth=AUTH
    )
    transitions_resp.raise_for_status()
    transitions = transitions_resp.json()["transitions"]

    transition_id = next(
        (t["id"] for t in transitions if t["name"].lower() == target_status.lower()),
        None
    )
    if not transition_id:
        raise ValueError(f"Transition '{target_status}' not found for {issue_key}. "
                         f"Available: {[t['name'] for t in transitions]}")

    response = requests.post(
        f"{JIRA_URL}/rest/api/3/issue/{issue_key}/transitions",
        json={"transition": {"id": transition_id}},
        headers=HEADERS,
        auth=AUTH
    )
    response.raise_for_status()
    return True


def add_jira_comment(issue_key: str, comment: str) -> bool:
    """Add a comment to a Jira issue."""
    payload = {
        "body": {
            "type": "doc",
            "version": 1,
            "content": [
                {"type": "paragraph", "content": [{"type": "text", "text": comment}]}
            ]
        }
    }
    response = requests.post(
        f"{JIRA_URL}/rest/api/3/issue/{issue_key}/comment",
        json=payload,
        headers=HEADERS,
        auth=AUTH
    )
    response.raise_for_status()
    return True
