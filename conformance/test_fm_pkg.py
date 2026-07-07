# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""[FM-PKG-0002] Build-provenance attestation + verify-before-install (keyed).

Exercises the full IMPLEMENTED offline rejection matrix of verify_before_install. The requirement's
architectural clauses — key-purpose separation of the signing root from ARCA identity, and the
Go-source locally-built-output attestation — are Inspection-level and deferred to the
deployed-substrate lane (§0.4); they are NOT claimed here."""
import pytest
from fmpkg import Attestation, Sbom, SbomEntry, VerificationError, verify_before_install
from fmpkg.attest import sha256_hex
from fmpkg.sign import LocalEd25519Signer

_ARTIFACT = b"pillar-wheel-bytes"


def _sbom():
    return Sbom(entries=(SbomEntry(identity="psycopg", version="3.1.18", digest=sha256_hex(b"dep"),
                                   ingress_status="mesh-attested"),))


def _attestation(sbom, **kw):
    base = dict(pillar="ibx", version="1.2.0", contract_version="1", source_repository="fiducial-mesh/core",
                source_revision="a" * 40, builder_principal="ki7mt-bob[bot]", build_recipe={"python": "3.11"},
                artifact_digest=sha256_hex(_ARTIFACT), sbom_digest=sbom.digest())
    base.update(kw)
    return Attestation(**base)


@pytest.mark.fm_conformance("FM-PKG-0002")
def test_fm_pkg_0002_verify_before_install_rejection_matrix():
    """A conformant install verifies OFFLINE and fails STRICT (single VerificationError) on ANY of:
    a broken source/build binding, a wrong artifact digest, a signature not from the pinned key, an
    SBOM-digest mismatch, or ambiguous artifact source. A bare digest+signature (no source/build
    binding) does not satisfy the attestation, and a names-only SBOM is non-conformant."""
    sbom = _sbom()
    att = _attestation(sbom)
    signer = LocalEd25519Signer()
    sig = signer.sign(att.canonical_bytes())

    verify_before_install(attestation=att, signature=sig, trusted_pubkey=signer.public_key(),
                          sbom=sbom, artifact_bytes=_ARTIFACT)                     # conformant -> no raise

    def _rejected(**over):
        kw = dict(attestation=att, signature=sig, trusted_pubkey=signer.public_key(),
                  sbom=sbom, artifact_bytes=_ARTIFACT)
        kw.update(over)
        with pytest.raises(VerificationError):
            verify_before_install(**kw)

    _rejected(artifact_bytes=b"tampered")                                         # wrong artifact digest
    _rejected(trusted_pubkey=LocalEd25519Signer().public_key())                  # signature not from the pinned key
    _rejected(attestation=_attestation(sbom, source_revision="b" * 40))          # source/build binding tamper
    _rejected(sbom=Sbom(entries=(SbomEntry(identity="x", version="9", digest=sha256_hex(b"z"),
                                           ingress_status="mesh-attested"),)))    # SBOM-digest mismatch
    _rejected(artifact_digest=att.artifact_digest)                               # both sources given (ambiguous)

    # the SBOM shall pin every dependency by identity+version+digest — a names-only (digest-less)
    # entry is non-conformant (permits dependency-byte substitution), refused on validate().
    with pytest.raises(ValueError):
        SbomEntry(identity="p", version="1", digest="", ingress_status="mesh-attested").validate()
