# Copyright (c) 2026 Marcin Zdun
# This code is licensed under MIT license (see LICENSE for details)

"""
The **proj_flow_cov.base.config** reads the ``.covcollect`` file, which
configures ``cov collect``.
"""

from dataclasses import dataclass
from pathlib import Path

from proj_flow.api import env

#: Name of the config file, looked for in the build directory.
FILENAME = ".covcollect"
#: Used by ``cov collect``, if there is no ``collect.output``.
DEFAULT_OUTPUT = "cov-collect.json"

_PREFIX = "collect."


@dataclass(frozen=True)
class CollectConfig:
    """
    The ``[collect]`` section of ``.covcollect``, with the same defaults, as
    the ones in ``cov collect``.
    """

    #: Root of the sources, ``collect.src-dir``.
    src_dir: Path
    #: Root of the binaries, ``collect.bin-dir``.
    bin_dir: Path
    #: Coverage written by ``cov collect``, ``collect.output``.
    output: Path


def load_collect_config(config: env.Config, rt: env.Runtime) -> CollectConfig:
    """Reads ``.covcollect`` from the current build directory."""
    build_dir = config.build_dir
    values = _read_values(build_dir / FILENAME, rt)

    # Directories are relative to .covcollect, the output is relative to bin-dir
    src_dir = build_dir / values.get("src-dir", "")
    bin_dir = build_dir / values["bin-dir"] if values.get("bin-dir") else src_dir
    output = bin_dir / (values.get("output") or DEFAULT_OUTPUT)
    return CollectConfig(src_dir=src_dir, bin_dir=bin_dir, output=output)


def _read_values(filename: Path, rt: env.Runtime) -> dict[str, str]:
    if not filename.is_file():
        # Expected in --dry-run, before the first build
        rt.message(f"{filename.as_posix()} not found", level=env.Msg.STATUS)
        return {}

    # The file uses the syntax of git config
    proc = rt.capture(
        *("git", "config", "--file", filename.as_posix()),
        *("--includes", "--null", "--list"),
        silent=True,
    )
    if proc.returncode != 0:
        rt.fatal(f"cannot read {filename.as_posix()}:", proc.stderr.strip())

    values: dict[str, str] = {}
    for entry in proc.stdout.split("\0"):
        key, _, value = entry.partition("\n")
        if key.startswith(_PREFIX):
            # As in cov, the last value wins
            values[key[len(_PREFIX) :]] = value
    return values
