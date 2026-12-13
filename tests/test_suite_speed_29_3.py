"""Tests for the Round 29.3 suite-speed decision (protocol §29.3).

Round 28.3's REUSE removed the duplicated suites and recorded a
watch: revisit when a single in-qa coverage run exceeds 1200s
local uncontended, when the CI slow-day estimate exceeds 1200s,
or when any single suite run's local margin to its guard falls
below 120s. Round 29.3 profiled the Round 28 main base, local,
sequential, uncontended (2026-12-13, a slow local day): fast
suite 646.31s, single coverage run 1761.46s (38.54s inside the
1800s outer guard), top-10 slowest tests 27.81% of fast-suite
wall time, per-file aggregation headed by test_dossier_refresh.py
(124.00s). The pre-registered rule then decided LEAVE: PARTITION
(a) holds (1761.46s > 1200s) and (c) holds (combined coverage
identical to the single run, same TOTAL and per-file rows), but
(b) fails — the two duration-balanced partitions measured 724.10s
and 1055.42s, summing to 1779.52s, more coverage work than
2 x 720s, so no disjoint 2-partition of this base can satisfy
(b); OPTIMISE (a) fails at 27.81% against the 40% threshold.
These tests pin the LEAVE outcome: the unchanged structure, the
unchanged guard values, and the recorded watch state, so a future
speed change must arrive through a new pre-registered decision
rather than by silently moving a guard or a structure these
numbers rest on.
"""
import inspect
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _amendment():
    text = (REPO_ROOT / "docs" / "round-29-protocol.md").read_text(
        encoding="utf-8")
    marker = "### 2026-12-13 — §29.3:"
    assert marker in text
    return text.split(marker, 1)[1]


def test_amendment_records_profile_and_decision():
    text = _amendment()
    # Step-1 profile numbers, from script output.
    for needle in ("646.31s", "1761.46s", "27.81%", "179.71s",
                   "635.69s", "124.00s", "13488", "1080"):
        assert needle in text, needle
    # PARTITION base measurement: both walls, the sum argument,
    # and the coverage-equality proof.
    for needle in ("724.10s", "1055.42s", "1779.52s",
                   "identical to the single-run"):
        assert needle in text, needle
    assert "Decision: **LEAVE**" in text
    # Condition-by-condition verdicts.
    assert "PARTITION (a) holds" in text
    assert "PARTITION (b) fails" in text
    assert "PARTITION (c) holds" in text
    assert "OPTIMISE (a) fails" in text


def test_watch_state_recorded_as_live():
    text = _amendment()
    assert "Watch state (recorded, live)" in text
    assert "38.54s" in text
    # The future candidates are recorded as candidates for a new
    # pre-registered item, not adopted under this one.
    assert "3-way" in text
    assert "future pre-registered" in text
    assert "No guard value is raised" in text


def test_guard_values_unchanged_by_leave():
    import sys
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import qa
    assert qa.STATUS_PART_TIMEOUT == 1200
    assert "timeout=1800" in inspect.getsource(qa._run)
    assert qa.STATUS_PART_TIMEOUT < 1800


def test_qa_comment_records_29_3_measurements():
    text = (REPO_ROOT / "scripts" / "qa.py").read_text(encoding="utf-8")
    assert "Round 29.3 (protocol §29.3 amendment, 2026-12-13)" in text
    assert "1761.46s" in text
    assert "38.54s" in text
    assert "27.81%" in text


def test_structure_unchanged_single_coverage_run():
    # LEAVE pins the REUSE structure: gate_tests runs one plain
    # suite and one coverage suite, with no partition/combine
    # machinery anywhere in the gate or status paths.
    qa_text = (REPO_ROOT / "scripts" / "qa.py").read_text(encoding="utf-8")
    gen_text = (REPO_ROOT / "scripts" / "generate_status.py").read_text(
        encoding="utf-8")
    for text in (qa_text, gen_text):
        assert '"combine"' not in text
        assert "coverage combine" not in text
        assert "data-file" not in text
        assert "xdist" not in text
    assert qa_text.count('"run", "-m", "pytest"') == 1
    assert gen_text.count('"run", "-m", "pytest"') == 1


def test_no_new_dependency_for_parallelism():
    # pytest-xdist and any other new dependency were excluded by
    # name in §29.3; LEAVE adds none.
    for name in ("requirements-dev.txt", "pyproject.toml"):
        text = (REPO_ROOT / name).read_text(encoding="utf-8")
        assert "xdist" not in text, name


def test_partition_arithmetic_is_the_recorded_reason():
    # The (b) failure is arithmetic, recorded so it cannot be
    # re-litigated as a split-choice question: both partitions at
    # or below 720s would need a sum at or below 1440s, but the
    # measured partition walls sum to 1779.52s.
    partition_walls = (724.10, 1055.42)
    single_coverage = 1761.46
    top10_sum, fast_wall = 179.71, 646.31
    assert sum(partition_walls) > 2 * 720
    assert single_coverage > 1200  # PARTITION (a)
    assert 1800 - single_coverage < 120  # watch margin condition
    assert top10_sum / fast_wall < 0.40  # OPTIMISE (a)
