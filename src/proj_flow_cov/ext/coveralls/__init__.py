# Copyright (c) 2026 Marcin Zdun
# This code is licensed under MIT license (see LICENSE for details)

"""
The **proj_flow_cov.ext.coveralls** sends the coverage gathered by
``cov collect`` to `Coveralls <https://coveralls.io>`_, as a parallel build. It
adds:

- the ``"Coveralls"`` step, which converts the coverage of a single
  configuration to a partial Coveralls report in ``build/artifacts/coverage``.
  If the configuration has ``upload_to_coveralls`` set, the step also uploads
  the report;
- the ``coveralls-finalize`` command, which closes the parallel build and
  summarizes all the partial reports from ``build/artifacts/coverage``.

The coverage itself comes from the ``"Test"`` step in
:mod:`proj_flow_cov.ext.cov`, so both extensions should be listed. The
command does not clash with ``coveralls`` from ``proj-flow-test-coverage``.

Anything sent to Coveralls needs the ``$COVERALLS_REPO_TOKEN``.
"""

from proj_flow_cov.ext.coveralls import steps
from proj_flow_cov.ext.coveralls.cli import finalize

__all__ = ["finalize", "steps"]
