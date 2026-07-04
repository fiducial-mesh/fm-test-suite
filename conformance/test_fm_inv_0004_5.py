# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-INV-0004.5] Genesis event class — bounded bootstrap exemption from IAM attribution (keyed)."""
import pytest
from act import EVENT_CLASS_GENESIS, Act, AttributionError, Event, GenesisError, GenesisSubtype

_GOOD_SUBTYPE = GenesisSubtype.IAM_INIT_ROSTER_SEED.value


def _genesis(**kw):
    base = dict(event_type="iam.roster.seed", payload={}, emission_id="g1",
                event_class=EVENT_CLASS_GENESIS, genesis_subtype=_GOOD_SUBTYPE,
                holder_fingerprints=("fp:a", "fp:b"))
    base.update(kw)
    return Event(**base)


@pytest.mark.fm_conformance("FM-INV-0004.5")
def test_fm_inv_0004_5_genesis_is_the_bounded_carve_out_from_runtime_attribution():
    """A RUNTIME event with no principal-id/session-id is rejected AT COMMIT ([FM-ACT-0003]); a
    GENESIS event is the bounded bootstrap carve-out — admitted only on holder-fingerprint
    attestation and a CLOSED genesis subtype, with no principal/session. (Runtime attribution is
    enforced at the ACT commit boundary; the genesis bound is enforced on the record.)"""
    act = Act()
    with pytest.raises(AttributionError):
        act.emit(Event(event_type="iam.roster.seed", payload={}, emission_id="g0"))   # unattributed runtime

    genesis = _genesis()
    assert act.emit(genesis)                                          # committed on the carve-out
    assert genesis.principal_id is None and genesis.session_id is None


@pytest.mark.fm_conformance("FM-INV-0004.5")
def test_fm_inv_0004_5_malformed_genesis_is_rejected_at_commit_the_carve_out_is_bounded():
    """The carve-out is BOUNDED, not a barn door: Act.emit REJECTS a genesis event with an
    unsanctioned subtype, with no holder-fingerprint attestation, or carrying runtime attribution —
    none can masquerade as a valid genesis to dodge [FM-ACT-0003]. (Enforced at the commit
    boundary, where the barn door would otherwise be.)"""
    act = Act()
    # Each malformed genesis CONSTRUCTS successfully (the record carries no validation); the bound is
    # enforced only at the commit boundary. Building outside pytest.raises proves the rejection comes
    # from act.emit, not construction — if validation ever moved to the record, these lines would
    # error and surface the drift instead of passing silently.
    bad_subtype = _genesis(genesis_subtype="totally-invented-subtype")   # off the closed subtype list
    no_attestation = _genesis(holder_fingerprints=())                    # no holder-fingerprint attestation
    with_attribution = _genesis(principal_id="watson", session_id="s1")  # genesis must not carry runtime attribution
    for malformed in (bad_subtype, no_attestation, with_attribution):
        with pytest.raises(GenesisError):
            act.emit(malformed)
