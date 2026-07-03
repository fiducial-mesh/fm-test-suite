# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-MCC-0012] Operational-state transitional clause (partial-load) — conformance (keyed).

This requirement governs a KNOWN, spec-sanctioned deviation state (the interim before IAM/PGE are
loaded). The behavior is asserted correct, then the verdict is **DEVIATED** — the test ran in a
deviation state operating as designed, not full operation. First real use of the DEVIATED lane."""
import pytest
from act import Act

from mcc.frame import FailStrict

from fm_test_suite.verdict import deviated


@pytest.mark.fm_conformance("FM-MCC-0012")
def test_fm_mcc_0012_partial_load_iam_absent_emits_substrate_unavailable_and_fails_strict(compose):
    act = Act()
    frame = compose(missing={"iam"}, act=act)                       # IAM pillar not loaded
    with pytest.raises(FailStrict):
        frame.dispatch("ibx", "inbox_read", credentials="watson", params={"message_id": "m-1"})
    types = [e.event.event_type for e in act.store.all_events()]
    assert "mcc.substrate_unavailable" in types                     # the single terminal for the interim
    # Behavior correct FOR THE DEVIATION — verdict DEVIATED, not a full-operation PASS.
    deviated("mcc-partial-load", "IAM pillar absent — [FM-MCC-0012] transitional interim, as designed")
