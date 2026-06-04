from fastapi import FastAPI
from app.webhooks.jenkins_webhook import app as jenkins_app
from app.webhooks.jira_webhook import router as jira_router

# Mount both webhook routers on the main app
jenkins_app.include_router(jira_router)

# Entry point: uvicorn main:jenkins_app --host 0.0.0.0 --port 8000
