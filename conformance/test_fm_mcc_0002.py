# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-MCC-0002] Single composed endpoint — agent data plane + operator surface on one app (keyed)."""
import pytest
from act import Act
from fastapi import FastAPI

from mcc.act_sink import ActSink
from mcc.frame import Frame
from mcc.plugins.iam_plugin import IamPlugin

from fm_test_suite.fixtures import seeded_roster


@pytest.mark.fm_conformance("FM-MCC-0002")
def test_fm_mcc_0002_agent_and_operator_planes_mount_on_one_app():
    """The fleet and operators point at ONE endpoint: the agent data plane
    (`/v1/dispatch/...`) and the operator surface (`/v1/operator/...`) are registered on a single
    app, not split across separate services."""
    from mcc.serve import register_agent_plane, register_operator_plane

    frame = Frame(handles={}, events=ActSink(Act(), frame_principal_id="mcc-frame"))
    frame.load(IamPlugin(seeded_roster()))

    app = FastAPI()
    register_agent_plane(app, frame)
    register_operator_plane(app, frame)

    paths = {getattr(r, "path", None) for r in app.routes}
    assert "/v1/dispatch/{plugin}/{op}" in paths      # agent data plane
    assert "/v1/operator/{plugin}/{op}" in paths      # operator surface — same app
