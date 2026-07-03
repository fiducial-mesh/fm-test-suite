# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""ACT immutability + ack conformance (keyed) — [FM-ACT-0001], [FM-ACT-0009]."""
import dataclasses

import pytest
from act import Act, ActUnavailable, Event


def _event(**kw):
    base = dict(event_type="mcc.dispatch_completed", payload={"a": "b"}, emission_id="e1",
                principal_id="watson", session_id="s1")
    base.update(kw)
    return Event(**base)


@pytest.mark.fm_conformance("FM-ACT-0001")
def test_fm_act_0001_committed_event_immutable_and_store_append_only():
    """A committed event is not modifiable in place (frozen), and the store is append-only —
    it grows, never rewrites prior records."""
    e = _event()
    with pytest.raises(dataclasses.FrozenInstanceError):
        e.principal_id = "eve"                       # immutable — cannot be re-attributed after commit
    act = Act()
    act.emit(e)
    first = act.store.all_events()[0]
    n0 = len(act.store.all_events())
    act.emit(_event(emission_id="e2"))
    assert len(act.store.all_events()) == n0 + 1     # append-only: grows
    assert act.store.all_events()[0] == first        # ...and never shadow-rewrites a prior record


@pytest.mark.fm_conformance("FM-ACT-0009")
def test_fm_act_0009_unavailable_act_is_no_ack():
    """A live ACT acks an emission; an unavailable ACT raises ActUnavailable — the caller MUST
    treat that as no-ack and fail strict (never a silent success)."""
    assert Act().emit(_event())                      # available -> ack (truthy)
    with pytest.raises(ActUnavailable):
        Act(available=False).emit(_event())          # unavailable -> no ack
