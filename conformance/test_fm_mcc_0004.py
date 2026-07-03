# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-MCC-0004] Centralized substrate handles — plugins request handles, never self-connect (keyed)."""
import pytest
from act import Act

from mcc.act_sink import ActSink
from mcc.frame import Frame, FrameLoadError


class _NeedsHandle:
    def __init__(self, handle):
        self._h = handle

    name = "needs-handle"
    provides_seam = None

    def operations(self):
        return []

    def required_handles(self):
        return [self._h]

    def init(self, frame):
        self.db = frame.handle("db")

    def shutdown(self):
        pass


def _frame():
    return Frame(handles={"db": lambda: None}, events=ActSink(Act(), frame_principal_id="mcc-frame"))


@pytest.mark.fm_conformance("FM-MCC-0004")
def test_fm_mcc_0004_unavailable_required_handle_is_rejected_at_load():
    """A plugin declaring a required substrate handle the frame does not hold is rejected at load
    (FrameLoadError) — it cannot silently proceed or self-connect."""
    f = _frame()
    plugin = _NeedsHandle("nonexistent-handle")
    plugin.name = "needs-missing"
    with pytest.raises(FrameLoadError):
        f.load(plugin)


@pytest.mark.fm_conformance("FM-MCC-0004")
def test_fm_mcc_0004_available_handle_is_injected():
    """A plugin's declared, available handle is injected by the frame at init — the plugin receives
    it from the frame rather than opening its own connection."""
    f = _frame()
    plugin = _NeedsHandle("db")
    f.load(plugin)
    assert callable(plugin.db)                     # the frame-held "db" handle, injected
