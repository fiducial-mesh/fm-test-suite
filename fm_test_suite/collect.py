# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""Coverage collection (design-note §7) — keyed conformance tests vs the spec-mandated denominator.

Coverage = `keyed / mandated`, both sides spec-derived (the mandated set comes from
`requirements.parse`, the keyed set from the `@fm_conformance` markers the plugin records). The
**UNCOVERED list is the standing backlog** (design §15) — self-surfacing, never silent.
"""
from __future__ import annotations

from dataclasses import dataclass

from .requirements import MandatedTest, parse


@dataclass
class CoverageReport:
    mandated: list[MandatedTest]
    covered: dict[str, str]              # requirement_id -> "pass" | "fail" | "deviated" | "known-gap"

    @property
    def mandated_ids(self) -> set[str]:
        return {m.requirement_id for m in self.mandated}

    @property
    def keyed(self) -> set[str]:
        return set(self.covered) & self.mandated_ids

    @property
    def uncovered(self) -> list[str]:
        return sorted(self.mandated_ids - set(self.covered))          # the standing backlog

    @property
    def unknown(self) -> list[str]:
        return sorted(set(self.covered) - self.mandated_ids)          # keyed to a non-mandated id

    def summary(self) -> str:
        n_m, n_k = len(self.mandated_ids), len(self.keyed)
        p = sum(1 for r in self.keyed if self.covered[r] == "pass")
        f = sum(1 for r in self.keyed if self.covered[r] == "fail")
        d = sum(1 for r in self.keyed if self.covered[r] == "deviated")
        g = sum(1 for r in self.keyed if self.covered[r] == "known-gap")
        pct = (100 * n_k // n_m) if n_m else 0
        return (f"conformance coverage: {n_k}/{n_m} keyed ({pct}%) — "
                f"pass={p} deviated={d} known-gap={g} fail={f}; uncovered={len(self.uncovered)}")


def build(spec_path, covered: dict[str, str]) -> CoverageReport:
    return CoverageReport(parse(spec_path), dict(covered))
