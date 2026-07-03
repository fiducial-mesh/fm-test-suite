# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""Target-substrate mode (design-note §5 / §10) — **what the assertions hit** (open question #1).

  --substrate=in-memory (default): seam doubles / fakes — fast, CI, no deployed mesh needed.
  --substrate=deployed:            the REAL running mesh — the binding conformance mode
                                   (SPEC-001 §0.4, "verified mechanically against the deployed
                                   substrate"). Endpoint from `FM_MESH_URL`.

This is orthogonal to the **execution host** (CI/dev now, a DPG cell later, §10) — that axis is
NOT modeled here; conflating them is the DPG either/or the note warns against. Deployed tests
**skip** when no endpoint is configured — never a false green.
"""
from __future__ import annotations

import os

import pytest


def pytest_addoption(parser):
    parser.addoption("--substrate", choices=["in-memory", "deployed"], default="in-memory",
                     help="target substrate the conformance assertions hit (design §5)")


def pytest_configure(config):
    # Session gate (Turing #2): --substrate=deployed with no endpoint would let a non-deployed-aware
    # test pass in-memory while claiming deployed coverage — a false green. Refuse the whole run.
    if config.getoption("--substrate") == "deployed" and not os.environ.get("FM_MESH_URL"):
        import pytest as _pytest
        _pytest.exit("--substrate=deployed requires FM_MESH_URL (the deployed mesh endpoint) — "
                     "refusing to run deployed mode against no substrate", returncode=2)


@pytest.fixture(scope="session")
def substrate(request) -> str:
    return request.config.getoption("--substrate")


@pytest.fixture(scope="session")
def mesh_url(substrate) -> str | None:
    """The deployed mesh endpoint in --substrate=deployed mode; None in-memory. Skips a deployed
    run with no `FM_MESH_URL` so an unconfigured deployed mode can never report a false pass."""
    if substrate != "deployed":
        return None
    url = os.environ.get("FM_MESH_URL")
    if not url:
        pytest.skip("--substrate=deployed requires FM_MESH_URL (the deployed mesh endpoint, e.g. https://192.168.1.190:8443)")
    return url


@pytest.fixture
def requires_deployed(substrate):
    """Mark a test as deployed-only — skips under in-memory."""
    if substrate != "deployed":
        pytest.skip("requires --substrate=deployed")
