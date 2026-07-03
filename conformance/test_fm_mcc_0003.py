# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-MCC-0003] IAM auth hook on every call — conformance (keyed)."""
import pytest

from mcc.frame import AuthDenied


@pytest.mark.fm_conformance("FM-MCC-0003")
def test_fm_mcc_0003_unauthenticated_call_denied_before_handler(compose, monkeypatch):
    """Every call authenticates through the IAM hook. An unknown/absent session is denied
    (AuthDenied) and the plugin handler is never reached."""
    ran = {"handler": False}

    def fake_read(message_id):
        ran["handler"] = True
        return {"id": message_id}

    monkeypatch.setattr("ibx.server.inbox_read", fake_read)
    frame = compose()                                  # full frame; "eve" is not on the roster
    with pytest.raises(AuthDenied):
        frame.dispatch("ibx", "inbox_read", credentials="eve", params={"message_id": "m-1"})
    assert ran["handler"] is False
