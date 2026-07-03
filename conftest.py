# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""Harness entry — registers the fm plugin (requirement keying, DEVIATED outcome, coverage)."""
pytest_plugins = ["pytester", "fm_test_suite.plugin", "fm_test_suite.modes", "fm_test_suite.fixtures"]
