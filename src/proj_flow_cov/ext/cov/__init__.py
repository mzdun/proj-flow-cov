# Copyright (c) 2026 Marcin Zdun
# This code is licensed under MIT license (see LICENSE for details)

"""
The **proj_flow_cov.ext.cov** gathers code coverage with
`cov <https://github.com/mzdun/cov>`_. It replaces the ``"Test"`` step and
adds the ``"Report"`` step and the ``cov setup`` command.

Both steps work on configurations with ``coverage`` set in the run matrix. In
any other case, or if there is no usable ``cov``, the ``"Test"`` step falls
back on the one registered before it, so this extension must be listed after
the one providing the tests, e.g. ``proj_flow.ext.cplusplus``.

The project needs a ``.covcollect`` in its build directory. The optional
settings, with their defaults, are:

.. code-block:: yaml

    cov:
      # Where to look for cov, before looking on PATH; {preset} is replaced
      # with the name of the current preset.
      directories: []
      # Where to export the HTML report with changes since the last release.
      html: build/html
"""

from proj_flow_cov.ext.cov import steps
from proj_flow_cov.ext.cov.cli import setup

__all__ = ["setup", "steps"]
