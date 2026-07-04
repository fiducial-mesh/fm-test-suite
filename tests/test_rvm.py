# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""RVM generator (SPEC-001 §0.5 · NASA App. D) — method-token grammar, matrix, and SOT-header render.

The RVM is the generated count-authority; its Conformance-test subset MUST equal the parse() mandated
denominator (they read the same annotations two ways — divergence is a bug), and its rows must derive
one-per-requirement per the §0.5 grammar."""
import textwrap

import pytest

from fm_test_suite.requirements import (
    _SOT_HEADER,
    _method_tokens,
    main,
    no_annotation_ids,
    parse,
    render_rvm,
    verification_matrix,
)

_SPEC = """\
#### `[FM-X-0001]` Alpha
*Verification: Conformance-test* — plain
#### `[FM-X-0002]` Beta
*Verification: Static-check + Conformance-test* — conjunctive
##### `[FM-X-0002.1]` Beta sub
**Verification: Conformance-test.** — bold + trailing period + decimal sub-id
#### `[FM-X-0003]` Gamma
*Verification (operational): Inspection of the deviation registry* — scope note, not a test
#### `[FM-X-0004]` Delta
*Verification: Inspection (current) / Conformance-test (post-op)* — phased
"""


def _write(tmp_path):
    spec = tmp_path / "spec.md"
    spec.write_text(textwrap.dedent(_SPEC))
    return spec


def test_method_tokens_grammar():
    assert _method_tokens("Conformance-test") == ("Conformance-test",)
    assert _method_tokens("Static-check + Conformance-test") == ("Static-check", "Conformance-test")
    assert _method_tokens("Inspection (current) / Conformance-test (post-IAM)") == ("Inspection", "Conformance-test")
    assert _method_tokens("Conformance-test.") == ("Conformance-test",)          # terminal punctuation
    assert _method_tokens("Inspection of the deviation registry") == ("Inspection",)  # scope note
    assert _method_tokens("Test") == ("Test",)                                   # base token, not confused w/ Conformance-test
    # Turing finding 1: a ` / ` (or ` + `) inside a free-form qualifier is NOT a method separator.
    assert _method_tokens("Inspection (foo / Conformance-test (future))") == ("Inspection",)
    # Turing finding 3: "Conformance-test" as a non-leading scope-note word must NOT leak as a method.
    assert _method_tokens("Test of the Conformance-test harness") == ("Test",)


def test_verification_matrix_one_row_per_requirement(tmp_path):
    rows = verification_matrix(_write(tmp_path))
    assert [r.requirement_id for r in rows] == ["FM-X-0001", "FM-X-0002", "FM-X-0002.1", "FM-X-0003", "FM-X-0004"]
    by_id = {r.requirement_id: r for r in rows}
    assert by_id["FM-X-0002"].methods == ("Static-check", "Conformance-test")
    assert by_id["FM-X-0004"].methods == ("Inspection", "Conformance-test")
    assert by_id["FM-X-0003"].conformance_test is False and by_id["FM-X-0001"].conformance_test is True


def test_rvm_conformance_subset_equals_mandated(tmp_path):
    """The invariant that makes the RVM the count-authority: its Conformance-test rows are exactly
    the parse() mandated denominator — two derivations of the same annotations must agree."""
    spec = _write(tmp_path)
    ct = {r.requirement_id for r in verification_matrix(spec) if r.conformance_test}
    mandated = {m.requirement_id for m in parse(spec)}
    assert ct == mandated                                    # X-0001, X-0002, X-0002.1, X-0004


def test_multiline_annotation_is_counted(tmp_path):
    """Annotations are frequently MULTI-LINE (method on line 1, prose + closing `*` wrapped below).
    The method token(s) must still be extracted — this is the [FM-INV-0004.5]/[FM-INV-0006] case that
    a require-closing-`*` reading would have dropped (136->134)."""
    spec = tmp_path / "spec.md"
    spec.write_text(
        "#### `[FM-X-0009]` Multi\n"
        "*Verification: Static-check + Conformance-test — the harness submits a malformed\n"
        "request and asserts the terminal is emitted against the deployed substrate.*\n")
    rows = verification_matrix(spec)
    assert rows[0].methods == ("Static-check", "Conformance-test") and rows[0].conformance_test


def test_out_of_block_verification_does_not_bleed(tmp_path):
    """Turing finding 2: a requirement with no annotation is NOT filled from an out-of-block
    `*Verification:*` in a later (non-requirement) section — a heading closes the window."""
    spec = tmp_path / "spec.md"
    spec.write_text(
        "#### `[FM-X-0010]` NoAnnotation\n"
        "Body text, but this requirement carries no Verification line.\n"
        "### Appendix Z\n"
        "*Verification: Conformance-test* — belongs to the appendix, not FM-X-0010\n")
    row = verification_matrix(spec)[0]
    assert row.requirement_id == "FM-X-0010" and row.methods == ()   # no bleed


def test_substring_trap_does_not_false_mandate(tmp_path):
    """Turing finding 3: a scope-note containing "Conformance-test" must NOT make the requirement
    Conformance-test-mandated. parse() and the RVM agree because they share one extraction."""
    spec = tmp_path / "spec.md"
    spec.write_text("#### `[FM-X-0011]` Eta\n*Verification: Test of the Conformance-test harness* — Test only\n")
    row = verification_matrix(spec)[0]
    assert row.methods == ("Test",) and row.conformance_test is False
    assert [m.requirement_id for m in parse(spec)] == []             # not in the mandated denominator


def test_strict_exits_nonzero_on_no_annotation(tmp_path, monkeypatch):
    """--strict (the CI gate's mode) exits non-zero and names the offending requirement when any
    requirement carries no §0.5 annotation — a structured check, not a grep of the RVM prose."""
    spec = tmp_path / "spec.md"
    spec.write_text("#### `[FM-X-0001]` NoAnnotation\nBody, but no Verification line.\n")
    assert no_annotation_ids(spec) == ["FM-X-0001"]
    monkeypatch.setattr("sys.argv", ["fm-mandated", str(spec), "--rvm", "--strict"])
    with pytest.raises(SystemExit) as ei:
        main()
    assert ei.value.code == 1


def test_strict_passes_a_fully_annotated_spec(tmp_path, monkeypatch, capsys):
    """--strict is a no-op on a spec where every requirement is annotated (0 defects — today's spec)."""
    spec = tmp_path / "spec.md"
    spec.write_text("#### `[FM-X-0001]` Ann\n*Verification: Conformance-test* — x\n")
    monkeypatch.setattr("sys.argv", ["fm-mandated", str(spec), "--rvm", "--strict"])
    main()                                               # no SystemExit
    assert "`[FM-X-0001]`" in capsys.readouterr().out    # the RVM still emitted


def test_render_rvm_sot_header_verbatim_and_row_per_requirement(tmp_path):
    out = render_rvm(_write(tmp_path), commit="abc1234")
    assert _SOT_HEADER.format(commit="abc1234") in out       # SOT header, verbatim, commit-stamped
    assert "GENERATED from §0.5 annotations at `abc1234`" in out
    for rid in ("FM-X-0001", "FM-X-0002.1", "FM-X-0004"):
        assert f"`[{rid}]`" in out                            # one row per requirement, incl. decimal sub-id
    assert out.count("\n|") >= 5 + 2                          # 5 data rows + header + separator
