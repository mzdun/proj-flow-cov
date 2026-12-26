# Copyright (c) 2026 Marcin Zdun
# This code is licensed under MIT license (see LICENSE for details)

"""
The **proj_flow_cov.ext.coveralls.header** describes the build and the commit in
a Coveralls report.
"""

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from proj_flow.api import env

from proj_flow_cov.ext.coveralls import github

_COMMIT_FIELDS = {
    "id": "%H",
    "author_name": "%aN",
    "author_email": "%aE",
    "committer_name": "%cN",
    "committer_email": "%cE",
    "message": "%B",
}


def report_header(flag_name: str, src_dir: Path, rt: env.Runtime) -> dict[str, Any]:
    """
    Builds everything in the partial report, except for the source files. There
    is no ``repo_token``, as the report may end up in public build artifacts.
    """
    service = _github_service() or {
        "service_name": "coveralls-universal",
        "service_job_id": None,
        "service_event_type": "manual",
    }
    rev = _described_commit(src_dir, rt)
    commit = _commit(rev, src_dir, rt)
    if "commit_sha" in service:
        # $GITHUB_SHA of a pull request is the merge commit
        service["commit_sha"] = commit["id"]

    branch = os.environ.get("GITHUB_HEAD_REF") or os.environ.get("GITHUB_REF_NAME")
    if not branch:
        branch = _git(src_dir, rt, "rev-parse", "--abbrev-ref", "HEAD").strip()

    return {
        **service,
        "run_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "parallel": True,
        "flag_name": flag_name,
        "git": {"branch": branch, "head": commit, "remotes": []},
    }


def _github_service() -> dict[str, Any] | None:
    get = os.environ.get
    if not get("GITHUB_ACTIONS"):
        return None

    run_id = get("GITHUB_RUN_ID")
    url = f"{get('GITHUB_SERVER_URL')}/{get('GITHUB_REPOSITORY')}/actions/runs/{run_id}"
    ref = get("GITHUB_REF", "").split("/")
    return {
        "service_name": "github",
        "repo_name": get("GITHUB_REPOSITORY"),
        # The same number is later used in `coveralls-finalize`
        "service_number": run_id,
        "service_job_id": get("GITHUB_JOB"),
        "service_branch": get("GITHUB_HEAD_REF") or get("GITHUB_REF_NAME"),
        "service_build_url": url,
        "service_job_url": url,
        "service_pull_request": ref[2] if ref[:2] == ["refs", "pull"] else None,
        "service_event_type": get("GITHUB_EVENT_NAME"),
        "service_attempt": get("GITHUB_RUN_ATTEMPT"),
        "commit_sha": get("GITHUB_SHA"),
    }


def _git(src_dir: Path, rt: env.Runtime, *args: str) -> str:
    proc = rt.capture("git", "-C", str(src_dir), *args, silent=True)
    if proc.returncode != 0:
        rt.fatal(f"git {args[0]} failed:", proc.stderr.strip())
    return proc.stdout


def _described_commit(src_dir: Path, rt: env.Runtime) -> str:
    """
    Returns the head of the pull request, if there is one. GitHub checks out
    its merge into the base branch, usually without fetching the head itself.
    """
    head = github.pull_request_head()
    if head is None:
        return "HEAD"

    git = ("git", "-C", str(src_dir))
    has_commit = (*git, "cat-file", "-e", f"{head}^{{commit}}")
    if rt.capture(*has_commit, silent=True).returncode == 0:
        return head
    rt.capture(*git, "fetch", "--quiet", "--no-tags", "--depth=1", "origin", head)
    if rt.capture(*has_commit, silent=True).returncode == 0:
        return head

    rt.message(f"cannot fetch {head}, describing HEAD", level=env.Msg.ALWAYS)
    return "HEAD"


def _commit(rev: str, src_dir: Path, rt: env.Runtime) -> dict[str, str]:
    pretty = "%x00".join(_COMMIT_FIELDS.values())
    log = _git(src_dir, rt, "log", "-1", f"--pretty=format:{pretty}", rev, "--")
    return dict(zip(_COMMIT_FIELDS, log.strip().split("\0")))
