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
# All Verification forms: `*Verification: …*`, bold `**Verification: …**`, and qualified
# `*Verification (operational): …*`. The method-expression is captured up to the closing emphasis
# `*` OR the ` — ` prose separator, whichever comes first. NOTE: annotations are frequently
# MULTI-LINE (method text on the first line, prose + closing `*` wrapped below) — so we must NOT
# require the closing `*` on this line (Turing finding 5 proposed that; it dropped the multi-line
# [FM-INV-0004.5]/[FM-INV-0006] annotations, 136→134). Trailing prose that leaks past the em-dash is
# harmless: _method_tokens only matches the closed method vocabulary, never prose words.
_VERIFICATION = re.compile(r"^\*{1,2}Verification(?:\s*\([^)]*\))?:\s*([^*—]*)")
# Any Markdown heading — a non-requirement heading (Appendix, changelog, sub-section) ENDS the
# current requirement's annotation window, so an out-of-block `*Verification:*` cannot bleed into it
# (Turing finding 2).
_ANY_HEADING = re.compile(r"^#{1,6}\s")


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


# Pinned [FM-PGE-0011] divergence_type enumeration at SPEC-001 v1.2.2 — the ONLY valid DEVIATED
# subtypes (interim fallback when --fm-spec is absent; divergence_subtypes() derives it from the
# spec's table). Guards the masquerade channel (Patton BLOCK-1): a deviation must cite a sanctioned
# subtype, else it FAILS — a relabeled fail cannot slip through with an invented subtype.
PGE0011_SUBTYPES_V1_2_2 = frozenset({
    "policy-block-mismatch", "identity-by-brief", "detect-layer-not-operational",
    "subagent-worktree-precursor", "crb-codified-by-convention", "mcc-partial-load",
    "akb-fail-open-on-irreversible-hook", "non-sovereign-reasoning", "pcs-convention-pattern",
    "vendor-spec-conflict", "gate-2-supplemental-only",
})

_SUBTYPE_ROW = re.compile(r"^\|\s*`([a-z][a-z0-9-]+)`\s*\|")
_VERSION = re.compile(r"^version:\s*(\S+)", re.MULTILINE)


def spec_version(spec_path: str | Path) -> str:
    """The SPEC-001 version from the frontmatter — stamped into coverage reports so a run always
    discloses which spec version it was measured against (Patton NIT / anti-drift)."""
    m = _VERSION.search(Path(spec_path).read_text(encoding="utf-8")[:400])
    return m.group(1) if m else "unknown"


def divergence_subtypes(spec_path: str | Path) -> frozenset[str]:
    """The active [FM-PGE-0011] `divergence_type` set, parsed from the enumeration table in the
    requirement (spec-derived — the valid DEVIATED subtypes; version bump re-derives, anti-drift)."""
    subs: set[str] = set()
    in_pge0011 = False
    for line in Path(spec_path).read_text(encoding="utf-8").splitlines():
        h = _REQ_HEADING.match(line)
        if h:
            in_pge0011 = h.group(1) == "FM-PGE-0011"
            continue
        if in_pge0011:
            m = _SUBTYPE_ROW.match(line)
            if m:
                subs.add(m.group(1))
    return frozenset(subs)


def parse(spec_path: str | Path) -> list[MandatedTest]:
    """The mandated conformance-test denominator — exactly the Conformance-test subset of the RVM.
    parse() and verification_matrix() share ONE extraction, so the denominator and the count-authority
    can never disagree (Turing finding 3); a spec version bump re-derives both (anti-drift, §9)."""
    return [MandatedTest(r.requirement_id, r.title, r.methods, "")
            for r in verification_matrix(spec_path) if r.conformance_test]


# ── Requirements Verification Matrix (SPEC-001 §0.5 · NASA/SP-2016-6105 Rev 2 App. D) ──────────────
# The RVM is the GENERATED machine interface: one row per [FM-*] requirement (every requirement, not
# just the Conformance-test subset parse() returns), keyed to its verification method token(s). The
# annotations in SPEC-001 are the normative source of truth (§0.5); this matrix is derived, and a CI
# equality gate makes hand-edits unmergeable.

# The closed method vocabulary (§0.5) — longest-first so `Conformance-test`/`Static-check` are matched
# before the base tokens they could be confused with.
_METHODS = ("Conformance-test", "Static-check", "Inspection", "Analysis", "Demonstration", "Test")

# Methods combine with ` + ` (conjunctive) or ` / ` (phased); each segment may carry a free-form
# scope-note (`of <artifact>`) and/or `(qualifier)` — harness-ignored per §0.5.
_METHOD_SEP = re.compile(r"\s+[+/]\s+")
# A parenthetical qualifier (innermost first, so nested `(a (b))` strips level-by-level). Removed
# BEFORE splitting so a ` + `/` / ` inside a free-form qualifier is never a method separator
# (Turing finding 1) — qualifiers are harness-ignored per §0.5.
_QUALIFIER = re.compile(r"\([^()]*\)")

# The SOT header §0.5 mandates VERBATIM on the generated matrix.
_SOT_HEADER = ("GENERATED from §0.5 annotations at `{commit}` — hand edits fail CI; "
               "the annotations are normative, this matrix is derived.")


def _method_tokens(expr: str) -> tuple[str, ...]:
    """Extract the closed-vocabulary method token(s) from a Verification method-expression, per the
    §0.5 grammar: split on ` + `/` / `, strip terminal punctuation, scope-notes, and qualifiers,
    and match each segment's leading token against the closed set (order-preserving, de-duplicated)."""
    prev = None
    while prev != expr:                          # strip qualifiers (incl. nested) before splitting
        prev = expr
        expr = _QUALIFIER.sub("", expr)
    tokens: list[str] = []
    for seg in _METHOD_SEP.split(expr):
        seg = seg.strip().rstrip(".").strip()
        for m in _METHODS:                       # longest-first
            if seg == m or seg.startswith(m + " "):
                tokens.append(m)
                break
    return tuple(dict.fromkeys(tokens))


@dataclass(frozen=True)
class RvmRow:
    """One Requirements Verification Matrix row — a requirement and its verification method(s)."""

    requirement_id: str
    title: str
    methods: tuple[str, ...]

    @property
    def conformance_test(self) -> bool:
        return "Conformance-test" in self.methods


def verification_matrix(spec_path: str | Path) -> list[RvmRow]:
    """One RvmRow per [FM-*] requirement heading, in document order, keyed to the method token(s)
    from its first Verification annotation (methods=() if a requirement carries none — a §0.5
    defect the matrix surfaces rather than hides)."""
    rows: list[RvmRow] = []
    cur_id: str | None = None
    cur_title = ""
    cur_methods: tuple[str, ...] | None = None

    def flush() -> None:
        if cur_id is not None:
            rows.append(RvmRow(cur_id, cur_title, cur_methods or ()))

    for line in Path(spec_path).read_text(encoding="utf-8").splitlines():
        if _ANY_HEADING.match(line):
            flush()
            h = _REQ_HEADING.match(line)
            if h:
                cur_id, cur_title, cur_methods = h.group(1), h.group(2).strip(), None
            else:
                cur_id, cur_title, cur_methods = None, "", None   # non-requirement section — closes the window
            continue
        if cur_id is not None and cur_methods is None:
            v = _VERIFICATION.match(line)
            if v:
                cur_methods = _method_tokens(v.group(1))
    flush()
    return rows


def render_rvm(spec_path: str | Path, commit: str) -> str:
    """Render the RVM as a Markdown artifact — SOT-header-stamped (§0.5 verbatim), one table row per
    requirement. `commit` is the SPEC-001 commit the matrix is derived from (caller/CI-supplied — the
    generator stays pure: no git, no clock)."""
    rows = verification_matrix(spec_path)
    version = spec_version(spec_path)
    header = _SOT_HEADER.format(commit=commit)
    ct = sum(1 for r in rows if r.conformance_test)

    out: list[str] = []
    out.append(f"<!-- {header} -->")
    out.append("")
    out.append("# Fiducial Mesh — Requirements Verification Matrix (RVM-001)")
    out.append("")
    out.append(f"> **{header}**")
    out.append(">")
    out.append(f"> SPEC-001 {version} · {len(rows)} requirements · {ct} Conformance-test-mandated. "
               f"NASA/SP-2016-6105 Rev 2, Appendix D structure — `[FM-*]` identifier → method(s).")
    out.append("")
    out.append("| `[FM-*]` | Requirement | Verification method(s) | Conformance-test |")
    out.append("|----------|-------------|------------------------|:----------------:|")
    for r in rows:
        methods = ", ".join(r.methods) if r.methods else "— (no annotation — §0.5 defect)"
        title = r.title.replace("|", "\\|")
        out.append(f"| `[{r.requirement_id}]` | {title} | {methods} | {'✓' if r.conformance_test else ''} |")
    out.append("")
    return "\n".join(out)


def no_annotation_ids(spec_path: str | Path) -> list[str]:
    """Requirement ids carrying no §0.5 Verification method — a 'not merge-ready' defect (§0.5).
    A structured check (the CI strict gate keys on this, not a fragile grep of the RVM prose)."""
    return [r.requirement_id for r in verification_matrix(spec_path) if not r.methods]


def main() -> None:
    import argparse
    import sys
    from collections import Counter

    ap = argparse.ArgumentParser(description="Derive the mandated denominator / RVM from SPEC-001 (§0.5).")
    ap.add_argument("spec", help="path to FIDUCIAL-MESH-SPEC-001.md")
    ap.add_argument("--rvm", action="store_true",
                    help="emit the Requirements Verification Matrix (Markdown) instead of the summary")
    ap.add_argument("--strict", action="store_true",
                    help="exit non-zero if any requirement carries no §0.5 Verification annotation "
                         "(a not-merge-ready defect) — the CI equality gate's strict mode")
    ap.add_argument("--commit", default="WORKING-TREE",
                    help="SPEC-001 commit stamped into the RVM SOT header (CI supplies the real sha)")
    ap.add_argument("--out", help="write the RVM to this file instead of stdout")
    args = ap.parse_args()

    if args.rvm:
        rvm = render_rvm(args.spec, args.commit)
        if args.out:
            Path(args.out).write_text(rvm + "\n", encoding="utf-8")
        else:
            print(rvm)

    if args.strict:
        defects = no_annotation_ids(args.spec)
        if defects:
            print(f"[strict] {len(defects)} requirement(s) carry no §0.5 Verification annotation "
                  f"(not merge-ready): {', '.join(defects)}", file=sys.stderr)
            raise SystemExit(1)

    if args.rvm:
        return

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
