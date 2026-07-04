# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""PGE evaluation conformance (keyed) — [FM-PGE-0002] determinism, [FM-PGE-0004] rule attribution."""
from dataclasses import dataclass, field

import pytest
from pge import Action, Effect, Pge, Rule, RuleCorpus, Stratum


@dataclass(frozen=True)
class _Identity:
    """Minimal [FM-IAM-0011]-shaped context (structural; satisfies pge's IdentityContext)."""
    principal_id: str = "watson"
    status: str = "active"
    principal_type: str = "agent"
    job_code: str = "M3"
    role: str = "agent"
    scopes: frozenset = field(default_factory=lambda: frozenset({"ibx.inbox.read"}))
    context_version: int = 1


def _deny_corpus() -> RuleCorpus:
    deny = Rule(rule_id="pge-s1-deny-0007", stratum=Stratum.S1, description="deny ibx reads",
                effect=Effect.DENY, predicate=lambda identity, action: action.declared_class == "ibx.inbox.read")
    return RuleCorpus([deny], policy_version="conf-v2")


@pytest.mark.fm_conformance("FM-PGE-0004")
def test_fm_pge_0004_deny_decision_carries_rule_id_and_version():
    """A PGE decision is attributable — a deny cites the stable rule-id that produced it and the
    policy version, so any decision is traceable to its rule."""
    d = Pge(_deny_corpus()).decide(
        _Identity(), Action(operation="inbox_read", declared_class="ibx.inbox.read"))
    assert d.effect is Effect.DENY
    assert d.rule_id == "pge-s1-deny-0007" and d.policy_version == "conf-v2"


@pytest.mark.fm_conformance("FM-PGE-0002")
def test_fm_pge_0002_evaluation_is_deterministic():
    """Same identity + action → the same decision every time (deterministic evaluation)."""
    pge = Pge(_deny_corpus())
    action = Action(operation="inbox_read", declared_class="ibx.inbox.read")
    d1 = pge.decide(_Identity(), action)
    d2 = pge.decide(_Identity(), action)
    assert (d1.effect, d1.rule_id, d1.policy_version) == (d2.effect, d2.rule_id, d2.policy_version)
