# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Agentics Labs LLC
"""The harness's OWN tests — the DEVIATED-outcome mechanics (via pytester, no real-id keying) and
the requirement parser. Kept OUT of conformance/ so they never inflate real coverage (Turing #1)."""
import textwrap


def test_deviation_is_exit_safe_shown_distinctly_and_junit_counts_it(pytester, tmp_path):
    """DEVIATED: displayed distinctly (D, not a silent pass), does NOT fail the gate (exit 0), and
    JUnit counts it as a real testcase with no failure (Turing #5 — no `tests="0"`)."""
    junit = tmp_path / "j.xml"
    pytester.makeconftest('pytest_plugins = ["fm_test_suite.plugin"]')
    pytester.makepyfile(test_dev="""
        import pytest
        from fm_test_suite.verdict import deviated
        @pytest.mark.fm_conformance("FM-INV-0001")
        def test_known_deviation():
            deviated("mcc-partial-load", "IAM absent — [FM-MCC-0012] interim")
    """)
    result = pytester.runpytest("--junitxml", str(junit))
    assert result.ret == 0                                 # does not fail the gate
    assert result.parseoutcomes().get("deviated") == 1     # shown distinctly, not silent-pass
    xml = junit.read_text()
    # JUnit counts it as a real testcase with no failure (Turing #5 — the tests="0" bug is gone).
    # DEVIATED's CI disclosure is the coverage report (design §7), not a JUnit property.
    assert 'tests="1"' in xml and 'failures="0"' in xml and 'errors="0"' in xml


def test_unknown_keyed_id_aborts_the_run(pytester, tmp_path):
    """A test keyed to a non-mandated id is a keying defect -> the run aborts non-zero (Turing #6)."""
    spec = tmp_path / "spec.md"
    spec.write_text("#### `[FM-X-0001]` real\n*Verification: Conformance-test* — x\n")
    pytester.makeconftest('pytest_plugins = ["fm_test_suite.plugin"]')
    pytester.makepyfile(test_u="""
        import pytest
        @pytest.mark.fm_conformance("FM-NOPE-9999")
        def test_bad():
            assert True
    """)
    result = pytester.runpytest("--fm-spec", str(spec))
    assert result.ret != 0                                 # keying defect -> run aborts non-zero (UsageError)


def test_parser_handles_dotted_bold_operational_excludes_inspection_and_static(tmp_path):
    from fm_test_suite.requirements import parse
    spec = tmp_path / "spec.md"
    spec.write_text(textwrap.dedent("""\
        #### `[FM-X-0001]` A
        *Verification: Conformance-test* — x
        ##### `[FM-X-0001.1]` sub
        **Verification: Conformance-test.** y
        #### `[FM-X-0002]` C
        *Verification (operational): Conformance-test* — z
        #### `[FM-X-0003]` D
        *Verification (deviation period): Inspection of the record* — not a test
        #### `[FM-X-0004]` E
        *Verification: Static-check* — no conformance test here
    """))
    ids = {m.requirement_id for m in parse(spec)}
    # dotted + bold + operational counted; deviation-inspection + static-only excluded
    assert ids == {"FM-X-0001", "FM-X-0001.1", "FM-X-0002"}


def test_deviation_with_unsanctioned_subtype_fails(pytester):
    """Masquerade guard (Patton BLOCK-1): a deviation citing an invented [FM-PGE-0011] subtype must
    FAIL, not record DEVIATED — a fail cannot slip through relabeled with a bogus subtype."""
    pytester.makeconftest('pytest_plugins = ["fm_test_suite.plugin"]')
    pytester.makepyfile(test_bad="""
        import pytest
        from fm_test_suite.verdict import deviated
        @pytest.mark.fm_conformance("FM-INV-0001")
        def test_bogus():
            deviated("totally-invented", "masquerade attempt")
    """)
    result = pytester.runpytest()
    assert result.ret != 0                              # unsanctioned subtype -> FAIL
    assert result.parseoutcomes().get("deviated", 0) == 0


def test_divergence_subtypes_parses_only_the_pge0011_table(tmp_path):
    from fm_test_suite.requirements import divergence_subtypes
    spec = tmp_path / "spec.md"
    spec.write_text(
        "#### `[FM-PGE-0011]` Divergence\n"
        "| `divergence_type` | Emitter | What |\n"
        "| `mcc-partial-load` | PGE | x |\n"
        "| `identity-by-brief` | IBX | y |\n"
        "#### `[FM-PGE-0012]` Other\n"
        "| `not-a-subtype` | z | z |\n"
    )
    # header row (`divergence_type` has an underscore) + other-requirement rows excluded
    assert divergence_subtypes(spec) == {"mcc-partial-load", "identity-by-brief"}
