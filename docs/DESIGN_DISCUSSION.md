# 🧠 QA Triage Agent — Design Discussion & Summary

This document captures the full design thinking, architecture decisions, and
build discussion behind the QA Triage Agent project.

---

## 💡 Problem Statement

As a **Senior Testing Lead** working with Jira and Jenkins, the core challenge was:

> "Test failures are a mix of actual bugs, broken test scripts, and bad test data.
> Triaging them manually, raising Jira tickets, waiting for fixes, and re-verifying
> takes too much time and human effort."

The goal was to build an **intelligent agent** that could:
- Automatically classify what kind of failure occurred
- Take the right action based on the category
- Close the loop end-to-end without manual intervention

---

## 🗂️ Failure Categories Identified

| Category | Description | Owner |
|----------|-------------|-------|
| `BUG` | Application/product code is broken. The test is correct but the feature fails | Dev Team |
| `SCRIPT_ISSUE` | Test automation script has a problem — wrong locator, bad assertion, outdated selector, syntax error | QA Team |
| `DATA_ISSUE` | Test data is missing, stale, or environment-specific data is not set up | Data Team |

---

## 🔄 End-to-End Agent Flow

### High-Level Design (Agreed Upon)

```
Jenkins Build Fails
        │
        ▼
┌──────────────────────┐
│     TRIAGE AGENT     │  ← Claude AI reads logs + classifies
└──────────────────────┘
        │
   ┌────┴────┬──────────────┐
   ▼         ▼              ▼
 BUG      SCRIPT          DATA
 ISSUE    ISSUE           ISSUE
   │         │               │
   ▼         ▼               ▼
Raise     Notify QA      Notify Data
Jira Bug  Team           Team
   │
   ▼
Jira: Status = QA Ready?
   │ (polling every 60s OR Jira webhook)
   ▼
Trigger Jenkins Rerun
   │
   ├── PASS → Jira: Mark Resolved ✅
   └── FAIL → Jira: Reopen Bug 🔁
```

### Step-by-Step Breakdown

**Step 1 — Classify the Failure**
- Jenkins sends the build log + test name + error message to the agent
- Claude AI reads the logs and returns a structured JSON classification:
  ```json
  {
    "category": "BUG",
    "reason": "Login API returns 500",
    "severity": "high",
    "summary": "Login fails with 500 error",
    "suggested_assignee_team": "dev"
  }
  ```

**Step 2 — Route by Category**
- `BUG` → Call Jira API to create a bug with auto-filled summary, description, severity, and labels
- `SCRIPT_ISSUE` → Log and notify QA team. No Jira bug is raised (not a product defect)
- `DATA_ISSUE` → Log and notify Data team. Optionally raise a Jira task (not a bug)

**Step 3 — Watch Jira for QA Ready**
- Agent polls Jira every 60 seconds (configurable)
- OR Jira Automation sends a webhook when status changes to `QA Ready`
- Once `QA Ready` is detected, a comment is added and the Jenkins rerun is triggered

**Step 4 — Evaluate Rerun Result**
- Agent waits for the Jenkins build to complete
- `SUCCESS` → Transitions Jira issue to `Resolved` and adds a comment
- `FAILURE` → Reopens the Jira issue and notifies the dev team

---

## 🛠️ Technical Design Decisions

### Why Claude AI for Classification?
- Log files are unstructured text — regex rules would be brittle and hard to maintain
- Claude can reason about context: e.g. `NoSuchElementException` is a script issue,
  but `NullPointerException` in the app layer is a bug
- Returns structured JSON that the agent can act on immediately

### Why FastAPI for the Webhook Server?
- Lightweight and async-friendly
- Background threads allow Jenkins webhook to return instantly while triage runs
- Easy to extend with new routes (e.g. Slack webhooks, monitoring endpoints)

### Polling vs Webhook for Jira Status
| Approach | Pros | Cons |
|----------|------|------|
| **Polling** (default) | Simple, no Jira config needed | Slight delay, more API calls |
| **Jira Webhook** | Instant response, efficient | Requires Jira Automation setup |

Both approaches are implemented — polling is the default, webhook is optional.

### Why Separate Tools (jira_tools.py, jenkins_tools.py)?
- Clean separation of concerns — each file handles one external system
- Easy to swap or mock in tests
- Can be reused in other agents or scripts independently

---

## 📦 What Was Built

### Files Created

| File | Purpose |
|------|---------|
| `app/agent/classifier.py` | Claude AI prompt + JSON parser for failure classification |
| `app/agent/triage_agent.py` | Main orchestration — routes, polls, triggers, resolves |
| `app/tools/jira_tools.py` | Jira REST API — create bug, get status, transition, comment |
| `app/tools/jenkins_tools.py` | Jenkins REST API — trigger build, poll result, fetch logs |
| `app/webhooks/jenkins_webhook.py` | FastAPI endpoint that receives Jenkins failure events |
| `app/webhooks/jira_webhook.py` | FastAPI endpoint that receives Jira QA Ready events |
| `app/config/settings.py` | Centralised environment variable config |
| `main.py` | App entry point |
| `requirements.txt` | Python dependencies |
| `.env.example` | Credential template |
| `tests/test_classifier.py` | Unit tests for AI classifier (mocked Claude) |
| `tests/test_triage_flow.py` | End-to-end flow tests (all external calls mocked) |
| `README.md` | Full project documentation |

### Tech Stack

| Layer | Technology |
|-------|------------|
| AI / LLM | Claude Sonnet (Anthropic) |
| Web Framework | FastAPI + Uvicorn |
| Bug Tracker | Jira REST API v3 |
| CI/CD | Jenkins REST API |
| Language | Python 3.10+ |
| Testing | pytest + unittest.mock |

---

## 🔑 Key Design Principles

1. **No false Jira bugs** — Script and data issues are filtered out before any ticket is created
2. **Full audit trail** — Every agent action (classify, trigger, resolve) is commented on the Jira ticket
3. **Non-blocking webhooks** — Jenkins gets an immediate `202 Accepted` response; triage runs in background
4. **Configurable polling** — `JIRA_POLL_INTERVAL` env var controls how often Jira is checked
5. **Timeout safety** — Polling loops have max timeout (48h for Jira, 10min for Jenkins build)
6. **Testable by design** — All external API calls are in isolated tool files, making mocking easy

---

## 🚀 How to Run (Quick Reference)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set up credentials
cp .env.example .env
# Edit .env with your Jira, Jenkins, and Anthropic keys

# 3. Start the agent server
uvicorn main:jenkins_app --host 0.0.0.0 --port 8000

# 4. Run tests
pytest tests/ -v
```

---

## 🔮 Future Enhancements Discussed

- **Slack notifications** for SCRIPT_ISSUE and DATA_ISSUE categories
- **Docker support** for easy deployment anywhere
- **Dashboard UI** to view triage history and classification stats
- **Multiple Jenkins jobs** per Jira issue support
- **Email notifications** as fallback to Slack

---

## 👤 Project Context

- **Role:** Senior Testing Lead
- **Tools in project:** Jira + Jenkins
- **Goal:** Eliminate manual triage, reduce back-and-forth between QA and Dev teams
- **Outcome:** Fully automated QA loop from failure detection to resolution

---

*Document generated from design discussion on 2026-06-04*
