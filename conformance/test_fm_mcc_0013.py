# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-MCC-0013] Audit emission via ACT — exactly one terminal event per call (keyed)."""
import pytest
from act import Act

# The closed terminal-event set per [FM-MCC-0013], version-pinned here (Patton NIT: this is a
# spec-drift surface — if [FM-MCC-0013] adds a terminal type, this set must be re-verified; a
# future brick derives it from the spec like the denominator/subtypes).
# NOTE (core#84): `mcc.agent_secret_path_denied` is a DECLARED member of this closed set and is now
# emitted at the frame boundary for an authenticated agent's privileged refusal ([FM-MCC-0009],
# closed by core#84). Its dedicated emission + principal-id/classifier assertions live in
# test_fm_mcc_0009.py; this set only checks the exactly-one-terminal membership invariant.
_TERMINALS = {"mcc.dispatch_completed", "mcc.auth_denied", "mcc.policy_denied",
              "mcc.policy_unavailable", "mcc.substrate_unavailable", "mcc.agent_secret_path_denied"}


@pytest.mark.fm_conformance("FM-MCC-0013")
def test_fm_mcc_0013_exactly_one_terminal_per_call(compose, monkeypatch):
    """Every call emits call_received then EXACTLY one terminal event to ACT (the closed terminal
    set) — no call is unterminated, none has two terminals."""
    act = Act()
    monkeypatch.setattr("ibx.server.inbox_read", lambda message_id: {"id": message_id})
    compose(act=act).dispatch("ibx", "inbox_read", credentials="watson", params={"message_id": "m-1"})
    types = [e.event.event_type for e in act.store.all_events()]
    assert types[0] == "mcc.call_received"
    assert len([t for t in types if t in _TERMINALS]) == 1
