# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""IAM identity lifecycle + context conformance (keyed) — [FM-IAM-0004/0005/0008/0010/0011]."""
import pytest
from iam import (
    IdentityContextResolver,
    IdentityRecord,
    PrincipalType,
    Roster,
    RosterWriteDenied,
    Status,
    TerminalStatus,
)

_PUB = "publish-pipeline"


def _roster() -> Roster:
    r = Roster(publish_principal=_PUB)
    r.publish(
        IdentityRecord(principal_id="watson", fingerprint="fp:watson", principal_type=PrincipalType.AGENT,
                       job_code="M3", role="agent", brief="training", status=Status.ACTIVE,
                       scopes=frozenset({"ibx.inbox.read"})),
        writer=_PUB)
    return r


@pytest.mark.fm_conformance("FM-IAM-0008")
def test_fm_iam_0008_roster_write_restricted_to_publish_pipeline():
    """The Roster is writable only through the single privileged Publish pipeline — any other
    writer is denied (RosterWriteDenied), for both publish and lifecycle mutation."""
    r = _roster()
    rec = IdentityRecord(principal_id="eve", fingerprint="fp:eve", principal_type=PrincipalType.AGENT,
                         job_code="x", role="agent", brief="x")
    with pytest.raises(RosterWriteDenied):
        r.publish(rec, writer="not-the-publisher")
    with pytest.raises(RosterWriteDenied):
        r.suspend("watson", writer="not-the-publisher")


@pytest.mark.fm_conformance("FM-IAM-0011")
def test_fm_iam_0011_resolver_returns_full_identity_context():
    """The context PGE consumes carries the full [FM-IAM-0011] field set."""
    ctx = IdentityContextResolver(_roster()).resolve("watson")
    assert ctx.principal_id == "watson" and ctx.fingerprint == "fp:watson"
    assert ctx.principal_type is PrincipalType.AGENT and ctx.job_code == "M3" and ctx.role == "agent"
    assert ctx.status is Status.ACTIVE and ctx.scopes == frozenset({"ibx.inbox.read"})
    assert ctx.context_version >= 1


@pytest.mark.fm_conformance("FM-IAM-0010")
def test_fm_iam_0010_principal_type_is_stamped():
    """Every identity carries a principal-type stamp, surfaced in the resolved context."""
    assert IdentityContextResolver(_roster()).resolve("watson").principal_type is PrincipalType.AGENT


@pytest.mark.fm_conformance("FM-IAM-0004")
def test_fm_iam_0004_suspend_resume_bumps_status_and_version():
    """Suspend flips status to SUSPENDED and bumps context_version; resume restores ACTIVE and bumps
    again — a monotonic, attributable lifecycle transition."""
    r = _roster()
    v0 = IdentityContextResolver(r).resolve("watson").context_version
    r.suspend("watson", writer=_PUB)
    c1 = IdentityContextResolver(r).resolve("watson")
    assert c1.status is Status.SUSPENDED and c1.context_version > v0
    r.resume("watson", writer=_PUB)
    c2 = IdentityContextResolver(r).resolve("watson")
    assert c2.status is Status.ACTIVE and c2.context_version > c1.context_version


@pytest.mark.fm_conformance("FM-IAM-0005")
def test_fm_iam_0005_termination_is_permanent_no_resurrection():
    """Termination is permanent — a terminated identity admits no further mutation (TerminalStatus)
    via resume OR suspend, and the sharp resurrection vector — re-publishing the same principal_id
    over the terminated entry — is denied (RosterWriteDenied)."""
    r = _roster()
    r.terminate("watson", writer=_PUB)
    assert IdentityContextResolver(r).resolve("watson").status is Status.TERMINATED
    with pytest.raises(TerminalStatus):
        r.resume("watson", writer=_PUB)          # no resurrection via resume
    with pytest.raises(TerminalStatus):
        r.suspend("watson", writer=_PUB)         # nor via suspend
    with pytest.raises(RosterWriteDenied):       # nor by re-publishing over the terminated id
        r.publish(IdentityRecord(principal_id="watson", fingerprint="fp:reborn",
                  principal_type=PrincipalType.AGENT, job_code="M3", role="agent", brief="reborn"),
                  writer=_PUB)
