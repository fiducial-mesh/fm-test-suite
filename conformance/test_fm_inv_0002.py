# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-INV-0002] Fail strict — a missing policy seam (partial-load) fails strict (keyed)."""
import pytest

from mcc.frame import FailStrict


@pytest.mark.fm_conformance("FM-INV-0002")
def test_fm_inv_0002_missing_pge_fails_strict(compose):
    """With PGE absent (partial-load), an authenticated dispatch cannot resolve an allow decision
    and fails strict — the secure default, never a default-allow leak."""
    frame = compose(missing={"pge"})
    with pytest.raises(FailStrict):
        frame.dispatch("ibx", "inbox_read", credentials="watson", params={"message_id": "m-1"})
