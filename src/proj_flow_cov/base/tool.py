# Copyright (c) 2026 Marcin Zdun
# This code is licensed under MIT license (see LICENSE for details)

"""
The **proj_flow_cov.base.tool** finds the ``cov`` executable and its
report filters.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Iterator, cast

from proj_flow.api import env

#: The first version with ``cov collect`` and ``cov export``.
MIN_VERSION = (0, 27, 0)

_VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)")


def settings(rt: env.Runtime) -> dict[str, Any]:
    """Returns the ``cov`` section of the flow config."""
    return cast(dict[str, Any], rt.items.get("cov") or {})


def _candidates(config: env.Config, rt: env.Runtime) -> Iterator[Path]:
    filename = "cov.exe" if os.name == "nt" else "cov"
    for dirname in cast(list[str], settings(rt).get("directories") or []):
        # On Windows, a relative path with slashes cannot be executed
        path = rt.root.absolute() / dirname.replace("{preset}", config.preset)
        if (path / filename).is_file():
            yield path / filename

    on_path = shutil.which("cov")
    if on_path:
        yield Path(on_path)


def _version(executable: Path) -> tuple[int, ...] | None:
    try:
        proc = subprocess.run(
            [str(executable), "--version"],
            capture_output=True,
            check=False,
            encoding="UTF-8",
        )
    except OSError:
        return None
    match = _VERSION.search(proc.stdout) if proc.returncode == 0 else None
    return tuple(int(part) for part in match.groups()) if match else None


def find_cov(config: env.Config, rt: env.Runtime) -> str | None:
    """Finds the first ``cov``, which is new enough for this extension."""
    for executable in _candidates(config, rt):
        version = _version(executable)
        if version is not None and version >= MIN_VERSION:
            return str(executable)
        rt.message(f"{executable} is too old, or does not run")

    rt.message(
        f"cov {'.'.join(map(str, MIN_VERSION))} or newer was not found",
        level=env.Msg.STATUS,
    )
    return None


def find_filter(cov: str, name: str) -> Path | None:
    """Finds a filter installed with given ``cov``, as ``cov report -f`` does."""
    executable = Path(cov).resolve()
    version = _version(executable)
    if version is None:
        return None
    share = executable.parent.parent / "share" / f"cov-{version[0]}.{version[1]}"
    suffix = ".exe" if os.name == "nt" else ""
    filename = share / "filters" / f"{name}{suffix}"
    return filename if filename.is_file() else None
