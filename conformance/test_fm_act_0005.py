# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-ACT-0005] Session-chain integrity — hash-chained, tamper-evident (keyed)."""
import dataclasses

import pytest
from act import Act, Event, verify_session_chain


def _ev(eid):
    return Event(event_type="mcc.dispatch_completed", payload={}, emission_id=eid,
                 principal_id="watson", session_id="s1")


@pytest.mark.fm_conformance("FM-ACT-0005")
def test_fm_act_0005_session_chain_verifies_and_detects_tampering():
    """Committed events hash-chain within a session; verify_session_chain confirms an untampered
    chain and rejects one whose stored hash has been altered — the chain is tamper-evident."""
    act = Act()
    act.emit(_ev("e1"))
    act.emit(_ev("e2"))
    stored = list(act.store.all_events())
    assert verify_session_chain(stored) is True

    tampered = stored[:-1] + [dataclasses.replace(stored[-1], event_hash="0" * 64)]
    assert verify_session_chain(tampered) is False
