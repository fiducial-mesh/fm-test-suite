# fm-test-suite

The Fiducial Mesh **conformance / seam / system** test suite — the *executable projection* of
SPEC-001's `Verification:` clauses (design: `docs/DESIGN.md`, from `fiducial-mesh/devel`).

Five lanes: **unit** (stays in the pillars) · **conformance** (requirement-keyed) · **seam**
(pillar↔pillar) · **system/e2e** (whole composed mesh on the deployed substrate — the ship gate) ·
**performance** (Phoronix, orthogonal). Verdicts: PASS / FAIL / **DEVIATED**. The spec is the
oracle; the suite tracks the spec version.

## Coverage denominator (spec-derived)
```
fm-mandated /path/to/FIDUCIAL-MESH-SPEC-001.md
```
Derives the mandated conformance-test count per pillar from the tagged spec — the standing
backlog. Coverage = `keyed / mandated`, both sides spec-derived (anti-drift).

Status: **foundation in progress** (Watson drafted → Bob builds → Patton busts).
