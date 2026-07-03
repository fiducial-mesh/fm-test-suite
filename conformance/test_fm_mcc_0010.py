# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-MCC-0010] Judge-gate hook — conformance (keyed)."""
import pytest
from act import Act
from pge import Pge

from mcc.act_sink import ActSink
from mcc.frame import Frame, JudgeGateRequired, OpKind, Operation
from mcc.plugins.iam_plugin import IamPlugin
from mcc.plugins.pge_plugin import PgePlugin

from fm_test_suite.fixtures import allow_all_corpus, seeded_roster


def _gated_frame(captured):
    def danger(principal, target_id):
        captured["ran"] = target_id
        return {"deleted": target_id}

    class _Danger:
        name = "danger"
        provides_seam = None

        def operations(self):
            return [Operation("delete", OpKind.JUDGE_GATED, "danger.delete", handler=danger,
                              judge_gate=True, target_of=lambda p: p.get("target_id"))]

        def required_handles(self):
            return []

        def init(self, frame):
            pass

        def shutdown(self):
            pass

    frame = Frame(handles={}, events=ActSink(Act(), frame_principal_id="mcc-frame"))
    frame.load(IamPlugin(seeded_roster()))
    frame.load(PgePlugin(pge=Pge(allow_all_corpus())))
    frame.load(_Danger())
    return frame


@pytest.mark.fm_conformance("FM-MCC-0010")
def test_fm_mcc_0010_judge_gated_op_denied_without_confirmation():
    """A Judge-gated op dispatched without a matching elevated confirmation is denied
    (JudgeGateRequired) and the handler never runs — reaching the handler without a confirm would
    be a no-bypass violation."""
    captured = {}
    with pytest.raises(JudgeGateRequired):
        _gated_frame(captured).dispatch_operator(
            "danger", "delete", credentials="judge", params={"target_id": "x-9"})
    assert "ran" not in captured
