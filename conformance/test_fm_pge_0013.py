# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-PGE-0013] Fail-closed when PGE cannot decide — conformance (keyed).

Scope: this covers the ENGINE half — PGE itself raising PolicyUnavailable when it cannot produce a
decision. The two CONSUMER halves ([FM-PGE-0005] Gate-1 agent-code chokepoint and Gate-2 mesh
execution-surface chokepoint each failing closed on that signal) are deferred to the deployed lane."""
from dataclasses import dataclass, field

import pytest
from pge import Action, Effect, Pge, PolicyUnavailable, Rule, RuleCorpus, Stratum


@dataclass(frozen=True)
class _Identity:
    principal_id: str = "watson"
    status: str = "active"
    principal_type: str = "agent"
    job_code: str = "M3"
    role: str = "agent"
    scopes: frozenset = field(default_factory=frozenset)
    context_version: int = 1


def _corpus():
    floor = Rule(rule_id="pge-s1-floor-0001", stratum=Stratum.S1, description="floor",
                 effect=Effect.DENY, predicate=lambda identity, action: False)
    return RuleCorpus([floor], policy_version="v1")


@pytest.mark.fm_conformance("FM-PGE-0013")
def test_fm_pge_0013_engine_down_fails_closed():
    """A PGE that cannot produce a decision (engine down) raises PolicyUnavailable — the consumer
    must fail closed, never default-allow."""
    with pytest.raises(PolicyUnavailable):
        Pge(_corpus(), available=False).decide(_Identity(), Action(operation="x", declared_class="c"))
