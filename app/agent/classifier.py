import anthropic
import json
from app.config.settings import ANTHROPIC_API_KEY

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

CLASSIFICATION_PROMPT = """You are a senior QA engineer analyzing a test failure.

Given the following test failure details, classify the issue into exactly ONE category:

CATEGORIES:
- BUG: The application/product code is broken. The test is correct but the feature fails.
- SCRIPT_ISSUE: The test automation script itself has a problem (wrong locator, bad assertion, outdated selector, import error, syntax error).
- DATA_ISSUE: The test data is missing, stale, incorrect, or environment-specific data is not set up.

TEST FAILURE DETAILS:
Test Name: {test_name}
Error Message: {error_message}
Stack Trace / Logs:
{logs}

Respond ONLY in this JSON format (no extra text):
{{
  "category": "BUG" | "SCRIPT_ISSUE" | "DATA_ISSUE",
  "reason": "one sentence explanation",
  "severity": "critical" | "high" | "medium" | "low",
  "summary": "short bug title if BUG, else brief description",
  "suggested_assignee_team": "dev" | "qa" | "data"
}}"""


def classify_failure(test_name: str, error_message: str, logs: str) -> dict:
    """Use Claude to classify a test failure into BUG / SCRIPT_ISSUE / DATA_ISSUE."""
    prompt = CLASSIFICATION_PROMPT.format(
        test_name=test_name,
        error_message=error_message,
        logs=logs
    )

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=512,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = message.content[0].text.strip()

    # Strip markdown code block if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    return json.loads(raw.strip())
