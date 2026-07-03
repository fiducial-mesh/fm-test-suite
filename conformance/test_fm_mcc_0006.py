# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-MCC-0006] Plugin contract — item-1/item-2 surface separation (keyed)."""
import pytest

from mcc.frame import NotOnAgentSurface


@pytest.mark.fm_conformance("FM-MCC-0006")
def test_fm_mcc_0006_item2_op_refused_on_agent_surface(compose):
    """Item-2 / operator ops are never reachable on the agent MCP surface — an agent dispatch of
    an operator-surface op (OPERATOR_READ) is refused, regardless of the caller's identity."""
    frame = compose()
    with pytest.raises(NotOnAgentSurface):
        frame.dispatch("ibx", "pending_approvals", credentials="watson")
