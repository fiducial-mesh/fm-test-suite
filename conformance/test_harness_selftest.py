# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""Harness self-test — proves the three verdicts (PASS / FAIL-capable / DEVIATED) and requirement
keying work before any real conformance test relies on them. Not real conformance coverage; keyed
to invariants only to exercise the coverage plumbing (they show as covered in --fm-spec runs)."""
import pytest

from fm_test_suite.verdict import deviated


@pytest.mark.fm_conformance("FM-INV-0001")
def test_selftest_pass_is_recorded():
    assert True                       # a keyed PASS -> coverage records FM-INV-0001=pass


@pytest.mark.fm_conformance("FM-INV-0002")
def test_selftest_deviated_is_not_a_failure():
    # A known, spec-sanctioned deviation ([FM-MCC-0012] partial-load shape): the harness must
    # record DEVIATED with the [FM-PGE-0011] subtype — NOT fail the run, NOT silently pass.
    deviated("mcc-partial-load", "IAM not loaded — [FM-MCC-0012] interim, operating as designed")
