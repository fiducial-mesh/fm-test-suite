# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""pytest plugin — requirement-ID keying + the DEVIATED verdict + coverage (design-note §4/§7).

Resolves open question #2. A test keys with `@pytest.mark.fm_conformance("FM-MCC-0005")`.

**DEVIATED mechanics (Turing #4/#5):** a test that raises `verdict.Deviation` is a known,
spec-sanctioned deviation — it must NOT fail the gate, but must NOT be a silent pass. It is
recorded as a **passed** pytest outcome (so exit-status and JUnit stay correct — no `tests="0"`)
carrying a `user_property` `fm_verdict=deviated` (+ the `[FM-PGE-0011]` subtype); the terminal shows
`D DEVIATED` and coverage records it as deviated. Detected in the `call` phase (where `deviated()`
is invoked); other phases are handled defensively but not relied on.

Coverage aggregates **worst-outcome** per requirement (fail > deviated > pass, Turing #6) so a
failing test for a requirement is never masked by a later passing one; a test keyed to a
**non-mandated** id is a keying defect and **fails the run** (Turing #6).
"""
from __future__ import annotations

import pytest

from . import collect
from .verdict import Deviation

_ORDER = {"pass": 0, "deviated": 1, "known-gap": 2, "fail": 3}   # worst wins


def pytest_addoption(parser):
    parser.addoption("--fm-spec", action="store", default=None,
                     help="path to FIDUCIAL-MESH-SPEC-001.md — enables coverage + keying validation")


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "fm_conformance(requirement): key a conformance test to a SPEC-001 [FM-*] id")
    config._fm_covered = {}                             # requirement_id -> worst verdict seen
    # Valid DEVIATED subtypes (Patton BLOCK-1): spec-derived from the [FM-PGE-0011] table when
    # --fm-spec is given, else the version-pinned v1.2.2 set. An unsanctioned subtype -> FAIL.
    from . import requirements
    spec = config.getoption("--fm-spec")
    config._fm_valid_subtypes = (requirements.divergence_subtypes(spec) if spec
                                 else requirements.PGE0011_SUBTYPES_V1_2_2)


def _requirement_of(item) -> str | None:
    m = item.get_closest_marker("fm_conformance")
    return m.args[0] if (m and m.args) else None


def _record(config, req: str, verdict: str) -> None:
    prev = config._fm_covered.get(req)
    if prev is None or _ORDER[verdict] > _ORDER[prev]:
        config._fm_covered[req] = verdict


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    is_dev = bool(call.excinfo and call.excinfo.errisinstance(Deviation))
    if is_dev:
        subtype = call.excinfo.value.subtype
        if subtype not in item.config._fm_valid_subtypes:
            # Masquerade guard (Patton BLOCK-1): an unsanctioned subtype is NOT a deviation — a fail
            # relabeled DEVIATED with an invented subtype must FAIL, never slip through. Leave the
            # report failed with a clear reason (mirror of the unknown-requirement-id keying gate).
            report.longrepr = (f"[fm] DEVIATED subtype {subtype!r} is not a valid [FM-PGE-0011] "
                               f"divergence_type — a deviation must cite a sanctioned subtype")
            is_dev = False
        else:
            report.outcome = "passed"                  # sanctioned deviation — not a failure
            report.longrepr = None
            report.user_properties.append(("fm_verdict", "deviated"))
            report.user_properties.append(("fm_subtype", subtype))
    if report.when != "call":
        return
    req = _requirement_of(item)
    if req:
        # An xfail (report.wasxfail set) is a TRACKED, documented conformance gap — a keyed test that
        # asserts the FULL requirement against an impl that doesn't yet meet it, pinned to a filed
        # issue. It is neither a pass (would mask the gap) nor a fail (a real red); it's a known-gap.
        # A strict XPASS re-raises as a real fail (report.passed False, no wasxfail) — the drift
        # signal that the gap closed and the xfail should be removed.
        if getattr(report, "wasxfail", None) is not None:
            verdict = "known-gap"
        elif is_dev:
            verdict = "deviated"
        else:
            verdict = "pass" if report.passed else "fail"
        _record(item.config, req, verdict)


def pytest_report_teststatus(report, config):
    if report.when == "call" and any(
            k == "fm_verdict" and v == "deviated" for k, v in getattr(report, "user_properties", [])):
        return "deviated", "D", ("DEVIATED", {"yellow": True})


def pytest_collection_modifyitems(config, items):
    # A conformance test keyed to a non-mandated SPEC-001 id is a keying DEFECT (Turing #6). The
    # keyed ids are known from the markers at COLLECTION — no results needed — so abort the whole
    # run reliably here (UsageError -> non-zero) rather than in sessionfinish (which didn't
    # propagate the exit code). Only enforced when --fm-spec is provided.
    spec = config.getoption("--fm-spec")
    if not spec:
        return
    from . import requirements
    mandated = {m.requirement_id for m in requirements.parse(spec)}
    keyed = {req for i in items if (req := _requirement_of(i))}
    unknown = sorted(keyed - mandated)
    if unknown:
        raise pytest.UsageError(
            f"[fm] conformance test(s) keyed to non-mandated SPEC-001 id(s) — keying defect: {unknown}")
    # A keyed xfail is a tracked known-gap; it MUST be strict=True. A non-strict xfail keeps `wasxfail`
    # on XPASS (Turing edge), so a CLOSED gap would silently stay known-gap forever instead of
    # re-surfacing as a fail — the drift signal is the whole point. Enforce strict at collection.
    for item in items:
        if _requirement_of(item):
            xf = item.get_closest_marker("xfail")
            if xf is not None and xf.kwargs.get("strict") is not True:
                raise pytest.UsageError(
                    f"[fm] keyed xfail must set strict=True for drift signalling — a non-strict xfail "
                    f"masks a closed gap as a permanent known-gap: {item.nodeid}")


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    covered = getattr(config, "_fm_covered", {})
    spec = config.getoption("--fm-spec")
    terminalreporter.write_line("")
    if not spec:
        terminalreporter.write_line(
            f"[fm] {len(covered)} requirement(s) keyed — pass --fm-spec <SPEC-001.md> for coverage vs mandated")
        return
    from . import requirements
    terminalreporter.write_line(
        f"[fm] SPEC-001 {requirements.spec_version(spec)} — {collect.build(spec, covered).summary()}")
