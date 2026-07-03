# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""pytest plugin — requirement-ID keying + the DEVIATED outcome + coverage reporting.

Resolves design-note open question #2 (DEVIATED marker mechanics). A test keys to a requirement
with `@pytest.mark.fm_conformance("FM-MCC-0005")`; if it raises `verdict.Deviation` it is recorded
DEVIATED (a distinct outcome, not FAIL — so a known `[FM-MCC-0012]`-style deviation is neither
noise nor silence). With `--fm-spec`, the terminal summary prints coverage vs the spec-derived
mandated denominator (`collect`/`requirements`).
"""
from __future__ import annotations

import pytest

from . import collect
from .verdict import Deviation


def pytest_addoption(parser):
    parser.addoption("--fm-spec", action="store", default=None,
                     help="path to FIDUCIAL-MESH-SPEC-001.md — enables conformance coverage vs mandated")


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "fm_conformance(requirement): key a conformance test to a SPEC-001 [FM-*] id")
    config._fm_covered = {}          # requirement_id -> verdict


def _requirement_of(item) -> str | None:
    m = item.get_closest_marker("fm_conformance")
    return m.args[0] if (m and m.args) else None


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call":
        return
    is_deviation = bool(call.excinfo and call.excinfo.errisinstance(Deviation))
    if is_deviation:
        report.outcome = "deviated"          # not "failed" — a known deviation, correct-as-designed
        report.longrepr = None               # suppress the traceback; it's not an error
        report.fm_subtype = call.excinfo.value.subtype
    req = _requirement_of(item)
    if req:
        item.config._fm_covered[req] = "deviated" if is_deviation else ("pass" if report.passed else "fail")


def pytest_report_teststatus(report, config):
    if getattr(report, "outcome", None) == "deviated":
        return "deviated", "D", ("DEVIATED", {"yellow": True})


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    covered = getattr(config, "_fm_covered", {})
    spec = config.getoption("--fm-spec")
    terminalreporter.write_line("")
    if not spec:
        terminalreporter.write_line(
            f"[fm] {len(covered)} requirement(s) keyed — pass --fm-spec <SPEC-001.md> for coverage vs mandated")
        return
    rep = collect.build(spec, covered)
    terminalreporter.write_line(f"[fm] {rep.summary()}")
    if rep.unknown:
        terminalreporter.write_line(f"[fm] WARNING: keyed to non-mandated id(s): {rep.unknown}")
