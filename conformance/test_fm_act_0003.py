# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-ACT-0003] Session-granular attribution — events carry principal-id + session-id (keyed)."""
import pytest
from act import Act


@pytest.mark.fm_conformance("FM-ACT-0003")
def test_fm_act_0003_terminal_carries_verified_principal_and_session(compose, monkeypatch):
    """A post-auth (principal-attributed) terminal carries the IAM-verified principal-id and a
    per-call session-id — the [FM-ACT-0003] runtime attribution contract."""
    act = Act()
    monkeypatch.setattr("ibx.server.inbox_read", lambda message_id: {"id": message_id})
    compose(act=act).dispatch("ibx", "inbox_read", credentials="watson", params={"message_id": "m-1"})
    terminal = act.store.all_events()[-1].event
    assert terminal.event_type == "mcc.dispatch_completed"
    assert terminal.principal_id == "watson"           # verified principal
    assert terminal.session_id                          # per-call session id
