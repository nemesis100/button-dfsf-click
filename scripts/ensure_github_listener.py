import json
import os
import sys
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen


WORKFLOW_FILE = "listener.yml"
ACTIVE_STATUSES = {"queued", "in_progress", "waiting", "requested", "pending"}
API_VERSION = "2026-03-10"


def has_active_run(runs):
    return any(run.get("status") in ACTIVE_STATUSES for run in runs)


def github_request(method, path, token, body=None):
    request = Request(
        f"https://api.github.com{path}",
        data=json.dumps(body).encode("utf-8") if body is not None else None,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": API_VERSION,
        },
        method=method,
    )
    try:
        with urlopen(request, timeout=30) as response:
            return response.status, response.read()
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        permission_hint = (
            " Verify GH_TOKEN is a fine-grained token for this repository "
            "with Actions read/write permission and that the token owner has "
            "write access."
            if error.code == 403 and method == "POST"
            else ""
        )
        raise RuntimeError(
            f"GitHub API request failed with HTTP {error.code}: {detail}"
            f"{permission_hint}"
        ) from error


def main():
    token = os.environ.get("GH_TOKEN")
    repository = os.environ.get("GH_REPOSITORY", "")
    ref = os.environ.get("GH_REF") or os.environ.get("CIRCLE_BRANCH")
    if not token:
        raise RuntimeError("Set GH_TOKEN in CircleCI project environment variables")
    if repository.count("/") != 1 or not all(repository.split("/", 1)):
        raise RuntimeError("Set GH_REPOSITORY to the GitHub owner/repository")
    if not ref:
        raise RuntimeError(
            "Set GH_REF or ensure CircleCI provides CIRCLE_BRANCH for this schedule"
        )

    owner, repo = repository.split("/", 1)
    workflow = quote(WORKFLOW_FILE, safe="")
    query = urlencode({"per_page": 100, "branch": ref})
    runs_path = (
        f"/repos/{owner}/{repo}/actions/workflows/{workflow}/runs?{query}"
    )
    _, response_body = github_request("GET", runs_path, token)
    response = json.loads(response_body)
    runs = response.get("workflow_runs")
    if not isinstance(runs, list):
        raise RuntimeError("GitHub API response did not contain workflow_runs")

    if has_active_run(runs):
        print(f"Listener workflow already has an active run on {ref}; no dispatch.")
        return

    dispatch_path = (
        f"/repos/{owner}/{repo}/actions/workflows/{workflow}/dispatches"
    )
    status, _ = github_request(
        "POST",
        dispatch_path,
        token,
        body={"ref": ref},
    )
    if status not in {200, 204}:
        raise RuntimeError(
            f"Expected HTTP 200 or 204 from workflow dispatch, got {status}"
        )
    print(f"Dispatched listener workflow for {repository}@{ref}.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Failed to ensure GitHub listener: {error}", file=sys.stderr)
        raise
