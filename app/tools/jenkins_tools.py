import time
import requests
from requests.auth import HTTPBasicAuth
from app.config.settings import JENKINS_URL, JENKINS_USER, JENKINS_TOKEN

AUTH = HTTPBasicAuth(JENKINS_USER, JENKINS_TOKEN)
HEADERS = {"Content-Type": "application/x-www-form-urlencoded"}


def trigger_jenkins_build(job_name: str, parameters: dict = None) -> dict:
    """Trigger a Jenkins job and return the queue item URL."""
    if parameters:
        url = f"{JENKINS_URL}/job/{job_name}/buildWithParameters"
        response = requests.post(url, params=parameters, auth=AUTH)
    else:
        url = f"{JENKINS_URL}/job/{job_name}/build"
        response = requests.post(url, auth=AUTH)

    response.raise_for_status()
    queue_url = response.headers.get("Location")
    return {"queued": True, "queue_url": queue_url, "job_name": job_name}


def get_build_result(job_name: str, build_number: int) -> str:
    """Get the result of a specific Jenkins build (SUCCESS, FAILURE, UNSTABLE, etc.)."""
    url = f"{JENKINS_URL}/job/{job_name}/{build_number}/api/json"
    response = requests.get(url, auth=AUTH)
    response.raise_for_status()
    data = response.json()
    return data.get("result")  # None if still running


def wait_for_build_result(job_name: str, queue_url: str, timeout: int = 600) -> str:
    """
    Poll until the queued build starts and finishes.
    Returns final result: SUCCESS | FAILURE | UNSTABLE | ABORTED
    """
    build_number = None
    deadline = time.time() + timeout

    # Wait for the build to move from queue to running
    while time.time() < deadline:
        resp = requests.get(f"{queue_url}api/json", auth=AUTH)
        if resp.status_code == 200:
            data = resp.json()
            executable = data.get("executable")
            if executable:
                build_number = executable["number"]
                break
        time.sleep(5)

    if not build_number:
        raise TimeoutError(f"Build for {job_name} never started within {timeout}s")

    # Wait for build to complete
    while time.time() < deadline:
        result = get_build_result(job_name, build_number)
        if result is not None:
            return result
        time.sleep(10)

    raise TimeoutError(f"Build {job_name}#{build_number} did not complete within {timeout}s")


def get_last_failed_build_log(job_name: str) -> str:
    """Fetch console log from the last failed Jenkins build."""
    url = f"{JENKINS_URL}/job/{job_name}/lastFailedBuild/consoleText"
    response = requests.get(url, auth=AUTH)
    response.raise_for_status()
    # Return last 3000 chars — enough context for LLM triage
    return response.text[-3000:]
