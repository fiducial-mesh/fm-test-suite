# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-MCC-0005] IAM-first load order — conformance (keyed). Patton's first-instance negative."""
import pytest
from act import Act

from mcc.act_sink import ActSink
from mcc.frame import Frame, FrameLoadError
from mcc.plugins.iam_plugin import IamPlugin
from mcc.plugins.ibx_plugin import IbxPlugin

from fm_test_suite.fixtures import seeded_roster


@pytest.mark.fm_conformance("FM-MCC-0005")
def test_fm_mcc_0005_dependent_load_before_iam_rejected():
    """The identity seam must load FIRST, enforced by construction (G1). A dependent plugin loaded
    before IAM — equivalently, IAM loaded after another plugin — is rejected AT LOAD (loud
    FrameLoadError), never silently deferred to a dispatch-time fail-strict."""
    frame = Frame(handles={"db": lambda: None}, events=ActSink(Act(), frame_principal_id="mcc-frame"))
    frame.load(IbxPlugin())                          # a dependent (non-identity) plugin loaded first
    with pytest.raises(FrameLoadError):
        frame.load(IamPlugin(seeded_roster()))       # IAM after a dependent → G1 rejects at load


class _AltIdentity:
    """A second identity-seam plugin — must not be able to rebind the already-bound auth seam."""
    name = "iam-alt"
    provides_seam = "identity"

    def validate_session(self, credentials):
        raise NotImplementedError

    def operations(self):
        return []

    def required_handles(self):
        return []

    def init(self, frame):
        pass

    def shutdown(self):
        pass


@pytest.mark.fm_conformance("FM-MCC-0005")
def test_fm_mcc_0005_identity_seam_binds_once_not_rebindable():
    """The identity seam binds ONCE by explicit `provides_seam` (never duck-typing) — a second
    identity-seam plugin cannot rebind the auth root; it is rejected loudly at load (G2)."""
    frame = Frame(handles={"db": lambda: None}, events=ActSink(Act(), frame_principal_id="mcc-frame"))
    frame.load(IamPlugin(seeded_roster()))
    with pytest.raises(FrameLoadError):
        frame.load(_AltIdentity())
