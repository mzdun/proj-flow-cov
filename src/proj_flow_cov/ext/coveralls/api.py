# Copyright (c) 2026 Marcin Zdun
# This code is licensed under MIT license (see LICENSE for details)

"""
The **proj_flow_cov.ext.coveralls.api** talks to Coveralls.
"""

import json
import os
import sys
from pathlib import Path
from typing import Any

import requests
from proj_flow.api import env

ENDPOINT = "https://coveralls.io"
TOKEN = "COVERALLS_REPO_TOKEN"
TIMEOUT = 120


def repo_token(rt: env.Runtime) -> str | None:
    """Reads the token, with a message, if it is missing."""
    token = os.environ.get(TOKEN)
    if not token:
        rt.message(f"${TOKEN} is not set, nothing is sent", level=env.Msg.ALWAYS)
    return token or None


def upload(path: Path, rt: env.Runtime) -> None:
    """Uploads a partial report, adding the token to it."""
    token = repo_token(rt)
    url = f"{ENDPOINT}/api/v1/jobs"
    if not token:
        return
    rt.print("POST", url, path.as_posix())
    if rt.dry_run:
        return

    try:
        report = json.loads(path.read_bytes())
    except (OSError, ValueError) as error:
        rt.fatal(f"cannot read {path.as_posix()}: {error}")
        return
    report["repo_token"] = token
    body = json.dumps(report).encode("UTF-8")
    answer = _post(url, files={"json_file": (path.name, body, "application/json")})
    rt.message(f"uploaded to {answer.get('url')}", level=env.Msg.STATUS)


def finish(build_num: str, rt: env.Runtime) -> str | None:
    """Closes a parallel build and returns its address, if there is any."""
    token = repo_token(rt)
    url = f"{ENDPOINT}/webhook"
    if not token:
        return None
    rt.print("POST", url, f"build_num={build_num}", "status=done")
    if rt.dry_run:
        return None

    payload = {"payload": {"build_num": build_num, "status": "done"}}
    answer = _post(url, params={"repo_token": token}, json=payload)
    return answer.get("url") if answer.get("done") is True else None


def _post(url: str, **kwargs) -> dict[str, Any]:
    try:
        response = requests.post(url, timeout=TIMEOUT, **kwargs)
    except requests.RequestException as error:
        # The message may contain the entire URL, together with the token
        reason = type(error).__name__
    else:
        if response.ok:
            try:
                answer = response.json()
            except ValueError:
                answer = None
            return answer if isinstance(answer, dict) else {}
        reason = f"{response.status_code} {response.reason}: {response.text[:500]}"

    print(f"proj-flow: error: POST {url} failed: {reason}", file=sys.stderr)
    raise env.StepFailed() from None
