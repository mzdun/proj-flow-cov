# Project Flow - Cov

[![Python package workflow badge](https://github.com/mzdun/proj-flow-cov/actions/workflows/release.yml/badge.svg)](https://github.com/mzdun/proj-flow-cov/actions)
[![PyPI version badge](https://img.shields.io/pypi/v/proj-flow-cov.svg)](https://pypi.python.org/pypi/proj-flow-cov)
[![PyPI License: MIT](https://img.shields.io/pypi/l/proj-flow-cov.svg)](https://pypi.python.org/pypi/proj-flow-cov)

**Project Flow - Cov** is an extension to the [Project Flow](https://github.com/mzdun/proj-flow), which gathers and reports code coverage of C++ projects with [cov](https://github.com/mzdun/cov). It needs `cov` 0.27.0 or newer.

## Setup

1. Add the package to `REQUIREMENTS` in `.flow/flow.py`:

   ```python
   REQUIREMENTS: dict[str, tuple[str, bool]] = {
       "proj-flow": exe(PROJ_FLOW_VERSION),
       "proj-flow-cov": mod("0.1.0"),
   }
   ```

2. Add the extension to `.flow/config.yml`, after the one providing the `Test` step, and the `Report` step to the commands, which should use it:

   ```yaml
   extensions:
     - proj_flow.ext.cplusplus
     - proj_flow_cov.ext.cov

   entry:
     report: [Build, Test, Report]
   ```

3. Set `coverage: true` for some of the configurations in `.flow/matrix.yml`.

4. Call `./flow cov setup` to copy `cov_coverage.cmake` to `.flow/cmake` and use it in `CMakeLists.txt`, before adding any target:

   ```cmake
   list(APPEND CMAKE_MODULE_PATH "${PROJECT_SOURCE_DIR}/.flow/cmake")
   include(cov_coverage)

   if (PROJECT_COVERAGE)
     cov_setup_coverage()
   endif()
   ```

5. Provide `.covcollect` in the build directory, e.g. with `configure_file`. See [Using cov in a project](https://github.com/mzdun/cov/blob/main/docs/usage.md).

6. Call `cov init` once, to create the repository for the reports.

## Steps

Both steps use `cov` only for the configurations with `coverage` set.

| Step | Without `cov`, or without `coverage` | With `cov` |
| ---- | ------------------------------------ | ---------- |
| `Test` | Runs the `Test` step registered before this extension | Runs `ctest` observed by `cov collect` |
| `Report` | Does nothing | Adds the coverage to the `cov` repository. If there is a `cov` tag for the current version of the project, shows and exports the changes since that tag |

If `report_answers.txt` exists in the build directory, it is passed to `cov report` as a file with additional arguments, such as the build properties.

## Configuration

All settings are optional and belong to the `cov` section of `.flow/config.yml`:

```yaml
cov:
  # Where to look for cov, before looking on PATH; {preset} is replaced
  # with the name of the current preset.
  directories: [build/latest/bin]
  # Where to export the HTML report.
  html: build/html
```
