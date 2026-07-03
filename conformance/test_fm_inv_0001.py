# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-INV-0001] No bypass — every call has exactly one terminal, even a raising handler (keyed)."""
import pytest
from act import Act


@pytest.mark.fm_conformance("FM-INV-0001")
def test_fm_inv_0001_raising_handler_still_commits_one_terminal(compose, monkeypatch):
    """A handler that raises must NOT let the call exit with only call_received and no terminal —
    it commits a failed terminal then re-raises, so every call has exactly one terminal event."""
    act = Act()

    def boom(message_id):
        raise RuntimeError("handler blew up")

    monkeypatch.setattr("ibx.server.inbox_read", boom)
    frame = compose(act=act)
    with pytest.raises(RuntimeError):
        frame.dispatch("ibx", "inbox_read", credentials="watson", params={"message_id": "m-1"})
    types = [e.event.event_type for e in act.store.all_events()]
    assert types == ["mcc.call_received", "mcc.dispatch_completed"]     # one terminal despite the raise
