# Copyright (c) 2026 Marcin Zdun
# This code is licensed under MIT license (see LICENSE for details)

"""
The **proj_flow_cov.ext.cov.cli.setup** provides the ``cov setup`` command.
"""

from importlib import resources
from typing import Annotated

from proj_flow.api import arg, env

MODULE = "cov_coverage"
USAGE = f"""\
To build with coverage, add to CMakeLists.txt, before any target:

    list(APPEND CMAKE_MODULE_PATH "${{PROJECT_SOURCE_DIR}}/.flow/cmake")
    include({MODULE})

    if (<your coverage option>)
      cov_setup_coverage()
    endif()
"""


@arg.command("cov")
def cov_command():
    """Set up code coverage with cov"""


@arg.command("cov", "setup")
def setup(
    rt: env.Runtime,
    force: Annotated[
        bool, arg.FlagArgument(help="Replace the module, if it was changed")
    ],
):
    """Copy the CMake module with the coverage flags to .flow/cmake"""

    filename = f"{MODULE}.cmake"
    content = (resources.files("proj_flow_cov") / "data" / filename).read_text("UTF-8")
    target = rt.root / ".flow" / "cmake" / filename

    if target.is_file():
        if target.read_text("UTF-8") == content:
            rt.message(f"{target.as_posix()} is up to date", level=env.Msg.STATUS)
            return 0
        if not force:
            rt.fatal(
                f"{target.as_posix()} differs from the one in the extension;",
                "use --force to replace it",
            )

    rt.print("cp", filename, target.as_posix())
    if not rt.dry_run:
        rt.mkdirs(str(target.parent), silent=True)
        target.write_text(content, encoding="UTF-8", newline="\n")
        if not rt.silent:
            print(USAGE)
    return 0
