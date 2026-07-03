# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""Parse SPEC-001's `Verification:` clauses into the MANDATED conformance-test denominator.

The spec is the oracle: every `[FM-*]` requirement whose body carries a
`*Verification: … Conformance-test*` clause is a mandated conformance test. This derives the
"N mandated" figure from the *tagged* spec itself — never hand-listed — so coverage (design-note
§7) is `keyed / mandated` with both sides spec-derived, and a spec version bump re-derives the
denominator automatically (the anti-drift rule, §9). Resolves design-note open question #3.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

# `#### `[FM-MCC-0005]` …` — 3+ hashes; id in backticks; DOTTED sub-ids (`[FM-INV-0003.1]`) are
# their OWN requirement, not the parent's (Turing #3).
_REQ_HEADING = re.compile(r"^#{3,}\s+`\[(FM-[A-Z]+-[0-9]+(?:\.[0-9]+)?)\]`\s*(.*)$")
# All Verification forms (Turing #3): `*Verification: …*`, bold `**Verification: …**`, and
# qualified `*Verification (operational): …*`. Capture the KINDS (up to the first `*` or em-dash);
# `(deviation period): Inspection …` correctly falls out (no "Conformance-test" in the kinds).
_VERIFICATION = re.compile(r"^\*{1,2}Verification(?:\s*\([^)]*\))?:\s*([^*—]*)")


@dataclass(frozen=True)
class MandatedTest:
    """One requirement that mandates a conformance test (the coverage denominator's unit)."""

    requirement_id: str          # e.g. "FM-MCC-0005"
    title: str                   # requirement heading title
    kinds: tuple[str, ...]       # ("Conformance-test",) | ("Static-check", "Conformance-test")
    verification: str            # first line of the Verification clause (for the report)

    @property
    def pillar(self) -> str:
        return self.requirement_id.split("-")[1]        # MCC, IAM, INV, PGE, ACT, PCS, …

    @property
    def test_name(self) -> str:
        # keying convention (design-note §11): test_fm_mcc_0005_*
        return "test_" + self.requirement_id.lower().replace("-", "_")


def parse(spec_path: str | Path) -> list[MandatedTest]:
    """Return the mandated conformance tests, attributed to the nearest preceding requirement
    heading. One entry per requirement id (first Conformance-test clause wins)."""
    mandated: list[MandatedTest] = []
    seen: set[str] = set()
    cur_id: str | None = None
    cur_title = ""
    for line in Path(spec_path).read_text(encoding="utf-8").splitlines():
        h = _REQ_HEADING.match(line)
        if h:
            cur_id, cur_title = h.group(1), h.group(2).strip()
            continue
        v = _VERIFICATION.match(line)
        if v and cur_id and cur_id not in seen:
            kinds = tuple(k.strip() for k in v.group(1).split("+") if k.strip())
            if any("Conformance-test" in k for k in kinds):
                seen.add(cur_id)
                mandated.append(MandatedTest(cur_id, cur_title, kinds, line.strip()))
    return mandated


def main() -> None:
    import argparse
    from collections import Counter

    ap = argparse.ArgumentParser(description="Derive the mandated conformance-test denominator from SPEC-001.")
    ap.add_argument("spec", help="path to FIDUCIAL-MESH-SPEC-001.md")
    args = ap.parse_args()

    tests = parse(args.spec)
    by_pillar = Counter(t.pillar for t in tests)
    print(f"MANDATED conformance tests (spec-derived denominator): {len(tests)}\n")
    for pillar, n in sorted(by_pillar.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  {pillar:5} {n:3}")
    print("\n  sample keyed names:")
    for t in tests[:6]:
        print(f"    {t.test_name}  ← [{t.requirement_id}] {t.title[:48]}")


if __name__ == "__main__":
    main()
