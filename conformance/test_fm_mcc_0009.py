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
    """A pillar exposing a PRIVILEGED (secret-rotation) operation."""
    name = "secret"
    provides_seam = None

    def operations(self):
        return [Operation(name="rotate_key", kind=OpKind.PRIVILEGED, auth_class="secret.rotate",
                          handler=lambda principal, **kw: {"rotated": True})]

    def required_handles(self):
        return []

    def init(self, frame):
        pass

    def shutdown(self):
        pass


@pytest.mark.fm_conformance("FM-MCC-0009")
def test_fm_mcc_0009_agent_cannot_reach_privileged_secret_path_op():
    """A PRIVILEGED (secret-rotation / lifecycle / admin) operation is refused on the agent surface
    AT THE FRAME BOUNDARY — an agent dispatch cannot reach the secret path, and enforcement is the
    frame's, not the plugin's."""
    frame = Frame(handles={}, events=ActSink(Act(), frame_principal_id="mcc-frame"))
    frame.load(IamPlugin(seeded_roster()))
    frame.load(PgePlugin(pge=Pge(allow_all_corpus())))
    frame.load(_SecretPlugin())

    with pytest.raises(NotOnAgentSurface):
        frame.dispatch("secret", "rotate_key", credentials="watson")
