# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-PGE-0001] Policy decision authority — the frame dispatches only on allow (keyed)."""
import pytest
from pge import Effect, Rule, RuleCorpus, Stratum

from mcc.frame import PolicyDenied


def _deny_reads():
    deny = Rule(rule_id="pge-s1-deny-0001", stratum=Stratum.S1, description="deny ibx reads",
                effect=Effect.DENY, predicate=lambda identity, action: action.declared_class == "ibx.inbox.read")
    return RuleCorpus([deny], policy_version="conf-v1")


@pytest.mark.fm_conformance("FM-PGE-0001")
def test_fm_pge_0001_deny_blocks_handler(compose, monkeypatch):
    """The frame asks PGE and dispatches ONLY on allow. A PGE deny raises PolicyDenied and the
    plugin handler never runs."""
    ran = {"handler": False}

    def fake_read(message_id):
        ran["handler"] = True
        return {"id": message_id}

    monkeypatch.setattr("ibx.server.inbox_read", fake_read)
    frame = compose(corpus=_deny_reads())
    with pytest.raises(PolicyDenied):
        frame.dispatch("ibx", "inbox_read", credentials="watson", params={"message_id": "m-1"})
    assert ran["handler"] is False
