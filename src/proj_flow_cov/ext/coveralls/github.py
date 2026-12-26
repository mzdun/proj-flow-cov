# Copyright (c) 2026 Marcin Zdun
# This code is licensed under MIT license (see LICENSE for details)

"""
The **proj_flow_cov.ext.coveralls.github** provides information on the pull
request the workflow runs for.
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

#: Numbers of the lines added in each file.
AddedLines = dict[str, set[int]]

_PAGE_SIZE = 100


def _pull_request() -> dict[str, Any]:
    path = os.environ.get("GITHUB_EVENT_PATH")
    if not path:
        return {}
    return json.loads(Path(path).read_bytes()).get("pull_request") or {}


def pull_request_head() -> str | None:
    """Returns the hash of the last commit in the pull request."""
    return _pull_request().get("head", {}).get("sha")


def _gh(*args: str) -> str | None:
    accept = ("-H", "Accept: application/vnd.github+json")
    try:
        proc = subprocess.run(
            ["gh", "api", *accept, *args],
            capture_output=True,
            check=False,
            encoding="UTF-8",
        )
    except OSError as error:
        print(f"-- cannot run gh: {error}", file=sys.stderr)
        return None
    if proc.returncode != 0:
        print("-- gh api failed:", proc.stderr.strip(), file=sys.stderr)
        return None
    return proc.stdout


def create_comment(body: str) -> bool:
    """Comments on the pull request. Needs ``pull-requests: write``."""
    url = _pull_request().get("comments_url")
    if not url:
        return False
    return _gh("--method", "POST", url, "-f", f"body={body}") is not None


def added_lines() -> AddedLines | None:
    """Finds the lines added by the pull request, or None outside of one."""
    url = _pull_request().get("url")
    if not url:
        return None

    result: AddedLines = {}
    page_no = 1
    while True:
        page = _gh(f"{url}/files?per_page={_PAGE_SIZE}&page={page_no}")
        if page is None:
            return None
        files = json.loads(page)
        for file in files:
            result[file["filename"]] = parse_patch(file.get("patch", ""))
        if len(files) < _PAGE_SIZE:
            return result
        page_no += 1


def parse_patch(patch: str) -> set[int]:
    """Returns the numbers of the lines added by a patch to a single file."""
    result: set[int] = set()
    line_no = 0
    for line in patch.split("\n"):
        if line.startswith("@@ "):
            # @@ -10,7 +12,8 @@ context
            line_no = int(line.split(" ")[2].lstrip("+").split(",")[0])
        elif not line.startswith(("-", "\\")):
            if line.startswith("+"):
                result.add(line_no)
            line_no += 1
    return result
