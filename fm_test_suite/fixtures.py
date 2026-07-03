# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""Harness-provided fixtures (design-note §6) — the partial-load matrix + cross-pillar seam doubles.

In-memory mode: real pillar seams over in-memory substrate (NEVER a live DB — the discipline the
composed-frame tests use). These remove the per-test `_compose` boilerplate (Bob's #2/#3) so seam
and conformance tests assert behavior, not setup.

The pillar packages (mcc/iam/pge/act) are imported **lazily inside** the fixtures, so importing
this plugin does not pull heavy deps into every pytest invocation (Turing run-note) — the
requirements/verdict/collect lanes run with no pillar install.
"""
from __future__ import annotations

import pytest

_PUB = "publish-pipeline"
_DEFAULT_FLEET = (("watson", "M3"), ("bob", "9975"), ("judge", "human"))
_DEFAULT_SCOPES = frozenset({"ibx.inbox.read", "ibx.approval.read", "ibx.approval.write",
                             "inbox.message.send"})


def seeded_roster(principals=_DEFAULT_FLEET, *, scopes=_DEFAULT_SCOPES):
    """A real Roster seeded with active fleet principals (seam double for the IAM identity seam)."""
    from iam import IdentityRecord, PrincipalType, Roster, Status
    roster = Roster(publish_principal=_PUB)
    for principal_id, job_code in principals:
        roster.publish(
            IdentityRecord(
                principal_id=principal_id, fingerprint=f"fp:{principal_id}",
                principal_type=PrincipalType.AGENT, job_code=job_code, role="agent",
                brief=principal_id, status=Status.ACTIVE, scopes=scopes),
            writer=_PUB)
    return roster


def allow_all_corpus():
    """S1 floor matching nothing → authenticated, scope-carrying calls reach default-allow."""
    from pge import Effect, Rule, RuleCorpus, Stratum
    floor = Rule(rule_id="pge-s1-floor-0001", stratum=Stratum.S1,
                 description="non-negotiable S1 floor (matches nothing)", effect=Effect.DENY,
                 predicate=lambda identity, action: False)
    return RuleCorpus([floor], policy_version="harness-v1")


@pytest.fixture
def compose():
    """Build a composed frame in a chosen partial-load state (the §6 fixture matrix):

        compose(missing=set())            -> full: IAM -> PGE -> IBX
        compose(missing={"iam"})          -> IAM-absent  ([FM-MCC-0012] substrate_unavailable[iam])
        compose(missing={"pge"})          -> PGE-absent  (substrate_unavailable[pge])
        compose(missing={"iam", "pge"})   -> both absent
    """
    from act import Act
    from mcc.act_sink import ActSink
    from mcc.frame import Frame
    from mcc.plugins.iam_plugin import IamPlugin
    from mcc.plugins.ibx_plugin import IbxPlugin
    from mcc.plugins.pge_plugin import PgePlugin
    from pge import Pge

    def _build(missing=frozenset(), *, corpus=None, roster=None, act=None):
        act = act if act is not None else Act()
        frame = Frame(handles={"db": lambda: None},          # in-memory conn stub; IBX ops monkeypatched
                      events=ActSink(act, frame_principal_id="mcc-frame"))
        if "iam" not in missing:
            frame.load(IamPlugin(roster or seeded_roster()))     # identity seam first ([FM-MCC-0005])
        if "pge" not in missing:
            frame.load(PgePlugin(pge=Pge(corpus or allow_all_corpus())))
        frame.load(IbxPlugin())                                  # a pillar (always present)
        return frame

    return _build
