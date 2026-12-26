# Copyright (c) 2026 Marcin Zdun
# This code is licensed under MIT license (see LICENSE for details)

"""
The **proj_flow_cov.ext.coveralls.steps** provides the ``"Coveralls"`` step.
"""

import json
import re
from pathlib import Path

from proj_flow.api import env, step

from proj_flow_cov.base.config import load_collect_config
from proj_flow_cov.base.tool import find_cov
from proj_flow_cov.ext.coveralls import api
from proj_flow_cov.ext.coveralls.convert import load_stripped, source_files
from proj_flow_cov.ext.coveralls.header import report_header

#: Partial reports, relative to the root of the project.
REPORTS_DIR = Path("build") / "artifacts" / "coverage"


def _report_path(build_name: str) -> Path:
    slug = re.sub(r"[^a-z0-9.]+", "-", build_name.lower()).strip("-")
    return REPORTS_DIR / f"coveralls_{slug}.json"


@step.register
class Coveralls(step.Step):
    """
    Converts the coverage collected by the ``"Test"`` step to a partial
    Coveralls report and uploads it, if ``upload_to_coveralls`` is set.
    """

    @property
    def name(self):
        """:meta private:"""
        return "Coveralls"

    @property
    def runs_after(self):
        """:meta private:"""
        return ["Test"]

    def is_active(self, config: env.Config, rt: env.Runtime) -> bool:
        """Checks, if the coverage was gathered."""
        return bool(config.items.get("coverage"))

    def run(self, config: env.Config, rt: env.Runtime) -> None:
        """Creates the partial report."""
        cov = find_cov(config, rt)
        if cov is None:
            # The "Test" step did not gather anything, either
            rt.message("there is no coverage for Coveralls", level=env.Msg.STATUS)
            return

        collect = load_collect_config(config, rt)
        path = _report_path(config.build_name or config.preset)

        if not rt.dry_run:
            if not collect.output.is_file():
                rt.fatal(f"{collect.output.as_posix()} not found; run Test first")
            coverage = load_stripped(cov, collect, config.compiler[0], rt)
            report = {
                **report_header(config.build_name, collect.src_dir, rt),
                "source_files": source_files(coverage, collect.src_dir, rt),
            }
            rt.mkdirs(str(path.parent), silent=True)
            text = json.dumps(report, ensure_ascii=False)
            path.write_text(f"{text}\n", encoding="UTF-8", newline="\n")
        rt.message(f"Coveralls report: {path.as_posix()}", level=env.Msg.STATUS)

        if config.items.get("upload_to_coveralls"):
            api.upload(path, rt)
