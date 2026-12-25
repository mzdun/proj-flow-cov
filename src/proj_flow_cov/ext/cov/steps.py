# Copyright (c) 2026 Marcin Zdun
# This code is licensed under MIT license (see LICENSE for details)

"""
The **proj_flow_cov.ext.cov.steps** replaces the ``"Test"`` step and provides the
``"Report"`` step.
"""

from proj_flow.api import env, release, step

from proj_flow_cov.base.config import load_collect_config
from proj_flow_cov.ext.cov.tool import find_cov, settings

PREVIOUS_TEST = step.get_registered("Test")

#: Additional arguments for ``cov report``, e.g. the build properties.
ANSWERS = "report_answers.txt"


@step.register(replace=True)
class CovTest(step.Step):
    """Runs tests in the project, observed by ``cov collect``."""

    @property
    def name(self):
        """:meta private:"""
        return "Test"

    @property
    def runs_after(self):
        """:meta private:"""
        return ["Build"]

    def is_active(self, config: env.Config, rt: env.Runtime) -> bool:
        """Checks with previous Test step, if it can run."""
        return PREVIOUS_TEST.is_active(config, rt) if PREVIOUS_TEST else False

    def platform_dependencies(self):
        """Checks with previous Test step, what are the dependencies."""
        return PREVIOUS_TEST.platform_dependencies() if PREVIOUS_TEST else []

    def directories_to_remove(self, config: env.Config, rt: env.Runtime):
        """Checks with previous Test step, which directories to remove."""
        return PREVIOUS_TEST.directories_to_remove(config, rt) if PREVIOUS_TEST else []

    def run(self, config: env.Config, rt: env.Runtime) -> None:
        """Runs the tests, falling back on previous Test step, if necessary."""
        cov = find_cov(config, rt) if config.items.get("coverage") else None
        if cov is None:
            if PREVIOUS_TEST:
                PREVIOUS_TEST.run(config, rt)
            return

        collect = [cov, "collect", "--preset", config.preset]
        rt.cmd(*collect, "--clean")
        rt.cmd(*collect, "--observe", "ctest", "--preset", config.preset)
        rt.cmd(*collect)


@step.register
class CovReport(step.Step):
    """
    Adds the coverage collected by the ``"Test"`` step to the ``cov``
    repository and shows, what has changed since the last release.
    """

    @property
    def name(self):
        """:meta private:"""
        return "Report"

    @property
    def runs_after(self):
        """:meta private:"""
        return ["Test"]

    def is_active(self, config: env.Config, rt: env.Runtime) -> bool:
        """Checks, if the coverage was gathered."""
        return bool(config.items.get("coverage"))

    def run(self, config: env.Config, rt: env.Runtime) -> None:
        """Reports the coverage."""
        cov = find_cov(config, rt)
        if cov is None:
            rt.message("coverage is not reported", level=env.Msg.STATUS)
            return

        answers = config.build_dir / ANSWERS
        rt.cmd(
            *(cov, "report", "--filter", "strip-excludes"),
            load_collect_config(config, rt).output.as_posix(),
            *([f"@{answers.as_posix()}"] if answers.is_file() else []),
            *("--", "-v", f"--compiler={config.compiler[0]}"),
        )

        tag = release.get_project(rt).tag_name
        if tag not in rt.capture(cov, "tag", silent=True).stdout.split():
            return

        html = str(settings(rt).get("html") or "build/html")
        rt.cmd(cov, "show", "--format=oneline", "--abbrev-hash", f"{tag}..")
        rt.cmd(cov, "export", "--html", html, f"{tag}..")
