import os
from dotenv import load_dotenv

load_dotenv()

# Jira
JIRA_URL = os.getenv("JIRA_URL")                      # e.g. https://yourorg.atlassian.net
JIRA_EMAIL = os.getenv("JIRA_EMAIL")
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN")
JIRA_PROJECT_KEY = os.getenv("JIRA_PROJECT_KEY")      # e.g. PROJ

# Jenkins
JENKINS_URL = os.getenv("JENKINS_URL")                # e.g. http://jenkins.yourorg.com
JENKINS_USER = os.getenv("JENKINS_USER")
JENKINS_TOKEN = os.getenv("JENKINS_TOKEN")

# Claude / Anthropic
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# Agent polling interval (seconds)
JIRA_POLL_INTERVAL = int(os.getenv("JIRA_POLL_INTERVAL", "60"))
