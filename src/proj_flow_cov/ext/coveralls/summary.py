# Copyright (c) 2026 Marcin Zdun
# This code is licensed under MIT license (see LICENSE for details)

"""
The **proj_flow_cov.ext.coveralls.summary** merges the partial reports into the
final one.
"""

import html
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

from proj_flow_cov.ext.coveralls.github import AddedLines

#: For each file, visit counts of relevant lines.
Coverage = dict[str, dict[int, int]]


class Rate(NamedTuple):
    """Number of relevant and visited lines."""

    label: str
    relevant: int
    visited: int

    @property
    def percent(self) -> float:
        """Visited lines, as a percentage of the relevant ones."""
        return self.visited * 100 / self.relevant

    @property
    def style(self) -> tuple[str, str]:
        """Emoji and terminal color for this rate."""
        if self.percent < 75:
            return "⛔", "1;31"
        if self.percent < 90:
            return "⚠️", "1;33"
        return "✅", "1;32"


def _merge(dst: Coverage, src: Coverage):
    for name, lines in src.items():
        target = dst.setdefault(name, {})
        for line, count in lines.items():
            target[line] = target.get(line, 0) + count


def _rates(coverage: Coverage, added: AddedLines | None) -> list[Rate]:
    def rate(label: str, lines: list[int]):
        return Rate(label, len(lines), sum(1 for count in lines if count))

    every = [count for lines in coverage.values() for count in lines.values()]
    result = [rate("Line coverage rate is", every)]
    if added is not None:
        new = [
            count
            for name, lines in coverage.items()
            for line, count in lines.items()
            if line in added.get(name, ())
        ]
        result.append(rate("New lines are covered at", new))
    return [item for item in result if item.relevant]


@dataclass
class Summary:
    """Coverage from all the partial reports."""

    combined: Coverage = field(default_factory=dict)
    builds: dict[str, Coverage] = field(default_factory=dict)

    @classmethod
    def load(cls, directory: Path) -> "Summary":
        """Loads all Coveralls reports from the directory and below it."""
        result = cls()
        for path in sorted(directory.rglob("*.json")):
            report = json.loads(path.read_bytes())
            # Other files, like the output of cov collect, may be stored here
            if not isinstance(report, dict) or "source_files" not in report:
                continue
            coverage: Coverage = {
                file["name"]: {
                    index + 1: count
                    for index, count in enumerate(file["coverage"])
                    if count is not None
                }
                for file in report["source_files"]
            }
            _merge(result.combined, coverage)
            # The builds on various versions of an OS may share the name
            build = report.get("flag_name") or path.stem
            _merge(result.builds.setdefault(build, {}), coverage)
        return result

    def render_terminal(
        self, added: AddedLines | None, url: str | None, use_color: bool
    ) -> str:
        """Renders the final report for the terminal."""

        def paint(color: str, text: str):
            return f"\033[{color}m{text}\033[m" if use_color else text

        lines = [paint("1;97", "Coverage report")]
        for name, coverage in [("", self.combined), *sorted(self.builds.items())]:
            if name:
                lines.extend(["", paint("0;34", name)])
            for rate in _rates(coverage, added):
                percent = paint(rate.style[1], f"{rate.percent:.2f}%")
                lines.append(f"  {paint('0;90', rate.label)} {percent}")
        if url:
            lines.extend(["", f"Build uploaded to Coveralls: {url}"])
        return "\n".join(lines)

    def render_comment(self, added: AddedLines | None, url: str | None) -> str:
        """Renders the final report for a comment in a pull request."""

        def section(coverage: Coverage, name: str = ""):
            lines = [f"<b>{html.escape(name)}</b>"] if name else []
            for rate in _rates(coverage, added):
                title = f"{rate.visited} lines visited out of {rate.relevant} relevant"
                lines.append(
                    f'{rate.label} <b><span title="{title}">{rate.percent:.2f}%'
                    f"</span></b> {rate.style[0]}"
                )
            return f"<p>{'<br/>\n'.join(lines)}</p>"

        parts = [
            "# Coverage report",
            section(self.combined),
            "<details>\n<summary><b>Coverage for each build</b></summary>",
            *(
                section(coverage, name)
                for name, coverage in sorted(self.builds.items())
            ),
            "</details>",
        ]
        if url:
            link = html.escape(url)
            parts.append(f'<p>Build uploaded to <a href="{link}">Coveralls</a>.</p>')
        parts.append("<!-- coverage-report:combined -->")
        return "\n\n".join(parts) + "\n"
