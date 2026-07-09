# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-MCC-0009] Agent-out-of-secret-path enforcement at the frame boundary (keyed)."""
import pytest
from act import Act
from pge import Pge

from mcc.act_sink import ActSink
from mcc.frame import Frame, NotOnAgentSurface, OpKind, Operation
from mcc.plugins.iam_plugin import IamPlugin
from mcc.plugins.pge_plugin import PgePlugin

from fm_test_suite.fixtures import allow_all_corpus, seeded_roster


class _SecretPlugin:
    """A pillar exposing a PRIVILEGED (secret-rotation) operation; records whether it ran."""
    name = "secret"
    provides_seam = None

    def __init__(self):
        self.ran = False

    def _rotate(self, principal, **kw):
        self.ran = True
        return {"rotated": True}

    def operations(self):
        return [Operation(name="rotate_key", kind=OpKind.PRIVILEGED, auth_class="secret.rotate",
                          handler=self._rotate)]

    def required_handles(self):
        return []

    def init(self, frame):
        pass

    def shutdown(self):
        pass


def _frame(act, plugin):
    frame = Frame(handles={}, events=ActSink(act, frame_principal_id="mcc-frame"))
    frame.load(IamPlugin(seeded_roster()))
    frame.load(PgePlugin(pge=Pge(allow_all_corpus())))
    frame.load(plugin)
    return frame


@pytest.mark.fm_conformance("FM-MCC-0009")
def test_fm_mcc_0009_agent_privileged_call_denied_at_frame_and_audited():
    """[FM-MCC-0009], in FULL — an agent-AUTHENTICATED call to a PRIVILEGED op shall be (a) denied at
    the frame boundary BEFORE the plugin handler runs, and (b) emit the distinct
    `mcc.agent_secret_path_denied` terminal to ACT carrying the agent's VERIFIED principal-id AND the
    targeted privileged-operation classifier — per the Verification clause: *"the denial event lands
    in ACT with the agent's principal-id and the targeted privileged-operation classifier."* Closed
    by core#84 (was a strict-xfail known-gap on core#83). The principal-id + classifier assertions
    are load-bearing: without them the test would pass on a wrong pre-auth/frame-attributed
    implementation that emits the terminal with no principal (fm-test-suite#8 — the masking pattern)."""
    act = Act()
    plugin = _SecretPlugin()
    frame = _frame(act, plugin)

    with pytest.raises(NotOnAgentSurface):
        frame.dispatch("secret", "rotate_key", credentials="watson")
    assert plugin.ran is False                                          # (a) denied before the handler ran

    # (b) the distinct terminal — principal-ATTRIBUTED to the verified agent + carrying the classifier
    denials = [se for se in act.store.all_events()
               if se.event.event_type == "mcc.agent_secret_path_denied"]
    assert len(denials) == 1
    ev = denials[0].event
    assert ev.principal_id == "watson"                                 # VERIFIED agent id (post-auth), not frame-attributed
    assert ev.payload["op_kind"] == "privileged"                       # the targeted privileged-operation classifier
    assert ev.payload["class"] == "secret.rotate"


@pytest.mark.fm_conformance("FM-MCC-0009")
def test_fm_mcc_0009_operator_surface_reaches_the_same_op():
    """The frame-boundary refusal is surface-specific, not a blanket deny: the same PRIVILEGED op
    DOES execute on the operator surface — so the agent-surface refusal is real separation, not
    refuse-everywhere. (This clause is met and passes; the audit-event clause above is now enforced,
    closed by core#84.)"""
    act = Act()
    plugin = _SecretPlugin()
    frame = _frame(act, plugin)
    result = frame.dispatch_operator("secret", "rotate_key", credentials="watson")
    assert plugin.ran is True and result == {"rotated": True}
