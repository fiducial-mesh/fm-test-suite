# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-INV-0004.5] Genesis event class — bounded bootstrap exemption from IAM attribution (keyed)."""
import pytest
from act import EVENT_CLASS_GENESIS, Act, AttributionError, Event, GenesisSubtype


@pytest.mark.fm_conformance("FM-INV-0004.5")
def test_fm_inv_0004_5_genesis_is_the_bounded_carve_out_from_runtime_attribution():
    """A RUNTIME event with no principal-id/session-id is rejected AT COMMIT ([FM-ACT-0003]); a
    GENESIS event is the bounded bootstrap carve-out — committed on holder-fingerprint attestation
    and a closed genesis subtype, with no principal/session. (Attribution is enforced at the ACT
    commit boundary, not on the Event record.)"""
    act = Act()
    with pytest.raises(AttributionError):
        act.emit(Event(event_type="iam.roster.seed", payload={}, emission_id="g0"))   # unattributed runtime

    genesis = Event(event_type="iam.roster.seed", payload={}, emission_id="g1",
                    event_class=EVENT_CLASS_GENESIS,
                    genesis_subtype=GenesisSubtype.IAM_INIT_ROSTER_SEED.value,
                    holder_fingerprints=("fp:a", "fp:b"))
    assert act.emit(genesis)                                          # committed on the carve-out
    assert genesis.principal_id is None and genesis.session_id is None
