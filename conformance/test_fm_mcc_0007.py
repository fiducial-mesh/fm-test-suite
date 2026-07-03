# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-MCC-0007] Operator surface — surface separation (keyed)."""
import pytest

from mcc.frame import NotOnAgentSurface


@pytest.mark.fm_conformance("FM-MCC-0007")
def test_fm_mcc_0007_agent_op_refused_on_operator_surface(compose):
    """The operator dispatch path admits only non-agent ops — an agent-surface op (READ) is refused
    on the operator surface, the mirror of item-2 ops being refused on the agent surface."""
    frame = compose()
    with pytest.raises(NotOnAgentSurface):
        frame.dispatch_operator("ibx", "inbox_read", credentials="judge")
