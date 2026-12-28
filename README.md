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

   With Visual Studio 2026, `cov_setup_coverage()` also finds the coverage tool installed with the compiler, which is much faster than OpenCppCoverage. To use it, `cov` 0.28.0 or newer needs its path and the programs to observe:

   ```ini
   [msvc]
       coverage-tool = @COV_MS_COVERAGE_TOOL@
       exec = bin/my-app
       exec = bin/test/*
   ```

   Set `COV_MS_COVERAGE_TOOL` to an empty string before `configure_file`, if it is not found. If the tests install any of these programs, call `cov_install_ms_coverage_runtime(<target> DESTINATION <dir>)` next to its `install(TARGETS)`; without it, the installed copies do not start while the coverage is gathered.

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

## Coveralls

The `proj_flow_cov.ext.coveralls` extension sends the same coverage to [Coveralls](https://coveralls.io) as a parallel build. Add it after `proj_flow_cov.ext.cov`, which gathers the coverage:

```yaml
extensions:
  - proj_flow.ext.cplusplus
  - proj_flow_cov.ext.cov
  - proj_flow_cov.ext.coveralls
```

The names do not clash with the `coveralls` command from `proj-flow-test-coverage`.

| Call | Result |
| ---- | ------ |
| `./flow run -s Coveralls` | For each configuration with `coverage` set, converts the output of `cov collect`, without the excluded lines, to a partial report in `build/artifacts/coverage`. Uploads it, if the configuration also has `upload_to_coveralls` set |
| `./flow coveralls-finalize` | Closes the parallel build of the current GitHub workflow and shows the final report from everything in `build/artifacts/coverage`. In a workflow for a pull request, also adds it as a comment |

Nothing is sent to Coveralls without `COVERALLS_REPO_TOKEN` in the environment. The token is not stored in the partial reports.

On GitHub, run the `Coveralls` step after `Test` in each build and store `build/artifacts/coverage` as an artifact, with a different `_coverage-*` name in each build. Then add a job, which needs all the builds and downloads the artifacts to the same directory:

```yaml
coverage:
  needs: build
  runs-on: ubuntu-latest
  permissions:
    contents: read # checkout
    pull-requests: write # comment with the final report
  steps:
    - uses: actions/checkout@v7
    - uses: actions/download-artifact@v8
      with:
        pattern: _coverage-*
        path: build/artifacts/coverage
    - run: python .flow/flow.py coveralls-finalize
      env:
        COVERALLS_REPO_TOKEN: ${{ secrets.COVERALLS_REPO_TOKEN }}
        GH_TOKEN: ${{ github.token }}
```

GitHub generates `github.token` for each job, with only the `permissions` listed there, so there is no secret to set up for it. It still needs to be passed as `GH_TOKEN`, which is where `gh` looks for it.

`coveralls-finalize` also sets the `has_coverage` output of the workflow step.
