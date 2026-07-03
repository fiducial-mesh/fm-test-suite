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


def _frame(plugin):
    frame = Frame(handles={}, events=ActSink(Act(), frame_principal_id="mcc-frame"))
    frame.load(IamPlugin(seeded_roster()))
    frame.load(PgePlugin(pge=Pge(allow_all_corpus())))
    frame.load(plugin)
    return frame


@pytest.mark.fm_conformance("FM-MCC-0009")
def test_fm_mcc_0009_agent_dispatch_is_refused_before_the_handler_runs():
    """A PRIVILEGED (secret-rotation) op is refused on the agent surface AT THE FRAME BOUNDARY —
    the refusal happens *before the plugin handler runs* (the handler never executes)."""
    plugin = _SecretPlugin()
    frame = _frame(plugin)
    with pytest.raises(NotOnAgentSurface):
        frame.dispatch("secret", "rotate_key", credentials="watson")
    assert plugin.ran is False                      # refused before reaching the handler


@pytest.mark.fm_conformance("FM-MCC-0009")
def test_fm_mcc_0009_operator_surface_reaches_the_same_op():
    """The refusal is surface-specific, not a blanket deny: the same PRIVILEGED op DOES execute on
    the operator surface — so the agent-surface refusal is real separation, not refuse-everywhere."""
    plugin = _SecretPlugin()
    frame = _frame(plugin)
    result = frame.dispatch_operator("secret", "rotate_key", credentials="watson")
    assert plugin.ran is True and result == {"rotated": True}
