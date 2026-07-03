# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""Verdicts — PASS / FAIL / **DEVIATED** (design-note §4).

A DEVIATED test *ran*, reached a **known, spec-sanctioned deviation** (e.g. `[FM-MCC-0012]`
partial-load), and that is correct-as-designed — neither a FAIL (noise) nor a silent PASS. It
carries the `[FM-PGE-0011]` divergence subtype so known deviations stay attributable.
"""
from __future__ import annotations

import enum
from typing import NoReturn


class Verdict(str, enum.Enum):
    PASS = "pass"
    FAIL = "fail"
    DEVIATED = "deviated"


class Deviation(Exception):
    """A conformance test reached a known deviation. The harness records DEVIATED, not FAIL/PASS."""

    def __init__(self, subtype: str, reason: str = "") -> None:
        self.subtype = subtype          # [FM-PGE-0011] divergence subtype, e.g. "mcc-partial-load"
        self.reason = reason
        super().__init__(f"DEVIATED[{subtype}]" + (f": {reason}" if reason else ""))


def deviated(subtype: str, reason: str = "") -> NoReturn:
    """Signal the test hit a known, spec-sanctioned deviation → DEVIATED with the PGE-0011 subtype."""
    raise Deviation(subtype, reason)
