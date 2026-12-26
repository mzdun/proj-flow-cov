# Copyright (c) 2026 Marcin Zdun
# This code is licensed under MIT license (see LICENSE for details)

"""
The **proj_flow_cov.ext.coveralls.cli.finalize** provides the
``coveralls-finalize`` command.
"""

import json
import os
import sys

from proj_flow.api import arg, env

from proj_flow_cov.ext.coveralls import api, github
from proj_flow_cov.ext.coveralls.steps import REPORTS_DIR
from proj_flow_cov.ext.coveralls.summary import Summary


@arg.command("coveralls-finalize")
def finalize(rt: env.Runtime):
    """Close the parallel Coveralls build and report on all its parts"""

    url: str | None = None
    build_num = os.environ.get("GITHUB_RUN_ID")
    if build_num:
        url = api.finish(build_num, rt)
    else:
        rt.message("not a GitHub workflow, nothing to close", level=env.Msg.STATUS)

    summary = Summary.load(rt.root / REPORTS_DIR)
    has_coverage = bool(summary.combined)
    if has_coverage:
        added = github.added_lines()
        print(summary.render_terminal(added, url, rt.use_color), file=sys.stderr)
        if not rt.dry_run:
            github.create_comment(summary.render_comment(added, url))
    else:
        rt.message(
            f"no Coveralls reports in {REPORTS_DIR.as_posix()}", level=env.Msg.ALWAYS
        )

    output = os.environ.get("GITHUB_OUTPUT")
    if output and not rt.dry_run:
        with open(output, "a", encoding="UTF-8") as github_output:
            print(f"has_coverage={json.dumps(has_coverage)}", file=github_output)
    return 0
