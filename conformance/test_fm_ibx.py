# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""IBX server-enforced gate + status-workflow conformance (keyed) — [FM-IBX-0003], [FM-IBX-0004].

IBX is SQL-backed; these exercise the validation layer that fires BEFORE any DB access — the
server-side enforcement that an agent cannot self-approve or write a Judge-only / undefined status.

Deferred to the deployed-substrate lane (real DB), and NOT covered here:
- [FM-IBX-0004] the transition-ORDER and terminal-state semantics (unread->read->...->done/rejected)
  — only the valid-status SET + Judge-only guard are in-memory; ordering needs the message row.
- [FM-IBX-0001] the full nine-field PCT contract, [FM-IBX-0008] routing-audit, [FM-IBX-0007/0009]
  worker-pool claim, [FM-IBX-0011/0012] telemetry/audit emission — all need the DB."""
import pytest
from ibx.server import inbox_mark


@pytest.mark.fm_conformance("FM-IBX-0003")
def test_fm_ibx_0003_agent_cannot_self_approve_server_enforced():
    """Server-side enforcement: an agent cannot set 'approved'/'rejected'. The gate is rejected
    pre-DB, so an agent cannot bypass it by self-approving an action/urgent message."""
    with pytest.raises(ValueError):
        inbox_mark("m-1", "approved", actor="watson")
    with pytest.raises(ValueError):
        inbox_mark("m-1", "rejected", actor="bob")


@pytest.mark.fm_conformance("FM-IBX-0004")
def test_fm_ibx_0004_status_workflow_judge_only_transitions_and_undefined_rejected():
    """The status workflow is a defined set: `approved`/`rejected` are Judge-only transitions
    (agents can't write them), and a status outside the defined workflow is rejected — enforced
    server-side, pre-DB."""
    with pytest.raises(ValueError):
        inbox_mark("m-1", "approved", actor="watson")     # Judge-only transition, not agent-writable
    with pytest.raises(ValueError):
        inbox_mark("m-1", "shipped", actor="watson")      # not a defined workflow status
