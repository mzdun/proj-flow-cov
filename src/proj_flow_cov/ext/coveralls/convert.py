# Copyright (c) 2026 Marcin Zdun
# This code is licensed under MIT license (see LICENSE for details)

"""
The **proj_flow_cov.ext.coveralls.convert** turns the output of ``cov collect``
into a list of source files, as expected by Coveralls.
"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from proj_flow.api import env

from proj_flow_cov.base.config import CollectConfig
from proj_flow_cov.base.tool import find_filter

STRIP_EXCLUDES = "strip-excludes"


def load_stripped(
    cov: str, collect: CollectConfig, compiler: str, rt: env.Runtime
) -> dict[str, Any]:
    """
    Loads the output of ``cov collect`` without the excluded lines, so Coveralls
    gets the same lines, as the ``cov`` repository.
    """
    strip = find_filter(cov, STRIP_EXCLUDES)
    if strip is None:
        rt.fatal(f"there is no {STRIP_EXCLUDES} filter installed with {cov}")
        raise env.StepFailed()

    args = [str(strip), "--src", str(collect.src_dir), "--compiler", compiler]
    rt.print(*args, "<", collect.output.as_posix(), raw=True)
    with collect.output.open("rb") as report:
        proc = subprocess.run(args, stdin=report, stdout=subprocess.PIPE, check=False)
    if proc.returncode != 0:
        print(f"proj-flow: error: {strip.name} ended in failure", file=sys.stderr)
        raise env.StepFailed()
    return json.loads(proc.stdout)


def source_files(
    report: dict[str, Any], src_dir: Path, rt: env.Runtime
) -> list[dict[str, Any]]:
    """Converts ``files`` of a ``cov`` report to Coveralls ``source_files``."""
    result: list[dict[str, Any]] = []
    for file in report["files"]:
        try:
            content = (src_dir / file["name"]).read_bytes()
        except FileNotFoundError:
            rt.message(f"{file['name']} not found, skipping", level=env.Msg.ALWAYS)
            continue
        result.append(_source_file(file, content))
    return result


def _source_file(file: dict[str, Any], content: bytes) -> dict[str, Any]:
    # cov has a count for each relevant line, counting from 1; Coveralls has
    # an item for every line of the file, with null for the ones not relevant
    counts = {int(line): count for line, count in file["line_coverage"].items()}
    line_count = max(len(content.splitlines()), *counts, 0)

    result = {
        "name": file["name"],
        # cov uses SHA-1
        "source_digest": hashlib.md5(content, usedforsecurity=False).hexdigest(),
        "coverage": [counts.get(line) for line in range(1, line_count + 1)],
    }
    if file.get("functions"):
        result["functions"] = file["functions"]
    return result
