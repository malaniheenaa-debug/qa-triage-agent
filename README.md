# 🤖 QA Triage Agent

An AI-powered QA automation agent that **automatically classifies test failures**, raises Jira bugs, monitors fix progress, reruns Jenkins tests, and resolves or reopens issues — with zero manual intervention.

---

## 🎯 What It Does

When a Jenkins build fails, this agent:

1. **Classifies** the failure using Claude AI → `BUG` / `SCRIPT_ISSUE` / `DATA_ISSUE`
2. **Routes** accordingly:
   - `BUG` → Raises a Jira bug automatically
   - `SCRIPT_ISSUE` → Notifies the QA team (no Jira bug)
   - `DATA_ISSUE` → Notifies the Data team (no Jira bug)
3. **Polls Jira** until the bug reaches `QA Ready` status
4. **Reruns Jenkins** automatically once the fix is ready
5. **Resolves** the Jira issue if tests pass ✅ — or **Reopens** if they still fail 🔁

---

## 🏗️ Architecture

```
Jenkins Build Fails
        │
        ▼
┌──────────────────┐
│   TRIAGE AGENT   │  ← Claude AI (Anthropic)
└──────────────────┘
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
Poll Jira → QA Ready?
   │
   ▼
Rerun Jenkins
   │
   ├── PASS → Jira: Resolved ✅
   └── FAIL → Jira: Reopened 🔁
```

---

## 📁 Project Structure

```
qa-triage-agent/
├── main.py                          # FastAPI app entry point
├── requirements.txt                 # Python dependencies
├── .env.example                     # Environment variable template
├── app/
│   ├── config/
│   │   └── settings.py              # Centralised config from .env
│   ├── agent/
│   │   ├── classifier.py            # Claude AI failure classifier
│   │   └── triage_agent.py          # Core orchestration logic
│   ├── tools/
│   │   ├── jira_tools.py            # Jira REST API integration
│   │   └── jenkins_tools.py         # Jenkins REST API integration
│   └── webhooks/
│       ├── jenkins_webhook.py       # Receives Jenkins failure events
│       └── jira_webhook.py          # Receives Jira QA Ready events
└── tests/
    ├── test_classifier.py           # Unit tests for AI classifier
    └── test_triage_flow.py          # End-to-end flow tests (mocked)
```

---

## ⚙️ Setup

### 1. Clone the Repository

```bash
git clone https://github.com/malaniheenaa-debug/qa-triage-agent.git
cd qa-triage-agent
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` and fill in your credentials:

```env
# Jira
JIRA_URL=https://yourorg.atlassian.net
JIRA_EMAIL=your@email.com
JIRA_API_TOKEN=your_jira_api_token
JIRA_PROJECT_KEY=PROJ

# Jenkins
JENKINS_URL=http://jenkins.yourorg.com
JENKINS_USER=your_jenkins_user
JENKINS_TOKEN=your_jenkins_api_token

# Claude (Anthropic)
ANTHROPIC_API_KEY=your_anthropic_api_key

# Polling interval (seconds)
JIRA_POLL_INTERVAL=60
```

### 5. Start the Server

```bash
uvicorn main:jenkins_app --host 0.0.0.0 --port 8000
```

---

## 🔗 Jenkins Configuration

In your Jenkins job → **Post-Build Actions** → **HTTP Request**:

| Field | Value |
|-------|-------|
| URL | `http://your-server:8000/webhook/jenkins-failure` |
| Method | `POST` |
| Content-Type | `application/json` |

**Request Body:**
```json
{
  "job_name": "${JOB_NAME}",
  "test_name": "${TEST_NAME}",
  "error_message": "${BUILD_LOG, maxLines=10}",
  "build_number": "${BUILD_NUMBER}"
}
```

---

## 🔗 Jira Automation (Optional — Event-Driven Mode)

Instead of polling, configure Jira Automation to call the agent when an issue moves to `QA Ready`:

- **Trigger:** Issue transitioned → `QA Ready`
- **Action:** Send webhook `POST` to `http://your-server:8000/webhook/jira-qa-ready`
- **Body:**
```json
{
  "issue_key": "{{issue.key}}",
  "job_name": "your-jenkins-job-name"
}
```

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

Expected output:
```
tests/test_classifier.py::test_classifies_as_bug          PASSED
tests/test_classifier.py::test_classifies_as_script_issue PASSED
tests/test_classifier.py::test_classifies_as_data_issue   PASSED
tests/test_triage_flow.py::test_bug_flow_resolves         PASSED
tests/test_triage_flow.py::test_script_issue_no_jira      PASSED
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/webhook/jenkins-failure` | Triggered by Jenkins on build failure |
| `POST` | `/webhook/jira-qa-ready` | Triggered by Jira when issue → QA Ready |
| `GET`  | `/health` | Health check |

---

## 🧠 AI Classification Logic

The agent sends the failure log + error message to **Claude Sonnet** with this classification schema:

| Category | When Used |
|----------|-----------|
| `BUG` | Application/product code is broken; test is correct |
| `SCRIPT_ISSUE` | Test automation script has wrong locator, bad assertion, syntax error |
| `DATA_ISSUE` | Test data is missing, stale, or environment-specific |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| AI / LLM | Claude Sonnet (Anthropic) |
| Web Framework | FastAPI |
| Bug Tracker | Jira REST API v3 |
| CI/CD | Jenkins REST API |
| Language | Python 3.10+ |
| Testing | pytest + unittest.mock |

---

## 🚀 Roadmap

- [ ] Slack notifications for SCRIPT_ISSUE and DATA_ISSUE
- [ ] Docker support
- [ ] Dashboard UI for triage history
- [ ] Support for multiple Jenkins jobs per Jira issue
- [ ] Email notifications

---

## 👤 Author

**Malani Heenaa** — QA Engineer  
GitHub: [@malaniheenaa-debug](https://github.com/malaniheenaa-debug)

---

## 📄 License

MIT License — feel free to use, modify, and distribute.
