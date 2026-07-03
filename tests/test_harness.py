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
    pytester.makepyfile(test_u="""
        import pytest
        @pytest.mark.fm_conformance("FM-NOPE-9999")
        def test_bad():
            assert True
    """)
    # -p loads the plugin early enough that its pytest_addoption fires so --fm-spec is recognized;
    # pytest_plugins in a makeconftest does NOT register addoptions (the inner run would reject
    # --fm-spec with a USAGE_ERROR, which non-specifically satisfies ret != 0 — a false pass).
    result = pytester.runpytest("-p", "fm_test_suite.plugin", "--fm-spec", str(spec))
    assert result.ret != 0                                 # keying defect -> run aborts non-zero
    result.stderr.fnmatch_lines(["*keying defect*FM-NOPE-9999*"])  # ...specifically the keying gate, not a usage error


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


def test_xfail_records_as_known_gap_not_fail(pytester, tmp_path):
    """A keyed xfail (a tracked conformance gap pinned to a filed issue) is recorded as known-gap —
    the build stays green (exit 0) and it is counted as neither a fail (a red) nor a pass (which
    would mask the gap). A strict XPASS re-surfaces as a real fail — the drift signal the gap closed."""
    spec = tmp_path / "spec.md"
    spec.write_text("#### `[FM-X-0001]` real\n*Verification: Conformance-test* — x\n")
    pytester.makepyfile(test_gap="""
        import pytest
        @pytest.mark.xfail(strict=True, reason="tracked gap: issue#99")
        @pytest.mark.fm_conformance("FM-X-0001")
        def test_gap():
            assert False                                 # impl does not meet the requirement yet
    """)
    result = pytester.runpytest("-p", "fm_test_suite.plugin", "--fm-spec", str(spec))
    assert result.ret == 0                               # xfail is exit-safe — build green
    assert result.parseoutcomes().get("xfailed") == 1
    result.stdout.fnmatch_lines(["*known-gap=1 fail=0*"])  # counted as known-gap, never a fail


def test_keyed_nonstrict_xfail_is_a_keying_defect(pytester, tmp_path):
    """A keyed xfail without strict=True is rejected at collection — a non-strict xfail would keep a
    closed gap masked as a permanent known-gap (Turing edge), defeating the drift signal."""
    spec = tmp_path / "spec.md"
    spec.write_text("#### `[FM-X-0001]` real\n*Verification: Conformance-test* — x\n")
    pytester.makepyfile(test_ns="""
        import pytest
        @pytest.mark.xfail(reason="no strict -> masks a closed gap")
        @pytest.mark.fm_conformance("FM-X-0001")
        def test_ns():
            assert False
    """)
    result = pytester.runpytest("-p", "fm_test_suite.plugin", "--fm-spec", str(spec))
    assert result.ret != 0
    result.stderr.fnmatch_lines(["*keyed xfail must set strict=True*"])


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
