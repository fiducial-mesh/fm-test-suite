# fm-test-suite

The Fiducial Mesh **conformance** test suite — the *executable projection* of
`FIDUCIAL-MESH-SPEC-001`'s §0.5 `Verification:` annotations. The spec is the oracle; the suite tracks
the spec version and never hand-lists what the spec can derive.

## Lanes

**unit** (stays in the pillars) · **conformance** (requirement-keyed to `[FM-*]`) · **seam**
(pillar↔pillar) · **system / e2e** (the whole composed mesh on the deployed substrate — the ship
gate) · **performance** (Phoronix, orthogonal).

Verdicts: **PASS** · **FAIL** · **DEVIATED** (a sanctioned `[FM-PGE-0011]` divergence — displayed
distinctly, never a silent pass) · **known-gap** (a tracked, strict `xfail` on a filed issue —
neither a pass that masks an unmet `shall` nor a red; it flips to a real fail the moment the gap
closes).

## The count-authority: `fm-mandated`

`fm-mandated` derives both the coverage denominator and the **Requirements Verification Matrix**
(`FIDUCIAL-MESH-RVM-001`) from the spec's §0.5 annotations — the single source every count in the doc
set derives from (SPEC, HDBK, and the paper cite it; none hand-count).

```sh
# the mandated conformance-test denominator, per pillar (the standing backlog)
fm-mandated FIDUCIAL-MESH-SPEC-001.md

# the Requirements Verification Matrix (NASA/SP-2016-6105 Rev 2, Appendix D structure)
fm-mandated FIDUCIAL-MESH-SPEC-001.md --rvm --commit <sha> --out FIDUCIAL-MESH-RVM-001.md
```

The RVM is generated, SOT-header-stamped, and CI-equality-gated in the spec repo — hand edits are
unmergeable. Coverage = `keyed / mandated`, both sides spec-derived (anti-drift).

## Running

```sh
pip install -e .            # plus the pillars it exercises: act iam pge ibx mcc fmpkg
pytest conformance/ tests/ --fm-spec /path/to/FIDUCIAL-MESH-SPEC-001.md
```

`--fm-spec` enables coverage vs the mandated denominator + the keying gate (a test keyed to a
non-mandated `[FM-*]` id aborts the run; a keyed `xfail` must be `strict`). The harness's own tests
live in `tests/`, kept out of `conformance/` so they never inflate real coverage.

## Provenance

Watson drafts the design → Bob builds → Turing (frontier) + Patton (adversarial) + Watson (cold
non-author) review → Judge merges. GPL-3.0-or-later.
