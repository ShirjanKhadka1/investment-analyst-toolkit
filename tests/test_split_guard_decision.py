"""Tests for the Round 27.1 split-guard decision (protocol §27.1).

The 900s per-run guard (STATUS_PART_TIMEOUT, Round 24.1) no longer
cleared the work it guards: measured on the Round 26 main base,
local and uncontended, the counts half took 431.03s wall and the
coverage half 1213.11s wall, and the CI slow-day coverage estimate
by the Round 26.1 method (slowest CI plain 298.56s x local ratio
2.81) was ~840s. Both pre-registered RAISE triggers fired (a half
over 900s local; CI estimate over 720s), so the guard was raised to
the pre-registered 1200s exactly. SPLIT FURTHER was recorded
unavailable: each half is one dominant subprocess. These tests pin
the resulting structure and the recorded decision, so a future
change to any guard fails loudly here first.
"""
import inspect
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import qa


def test_status_part_timeout_is_1200():
    # The pre-registered RAISE value, exactly — no other value was
    # substitutable after measurement (protocol §27.1).
    assert qa.STATUS_PART_TIMEOUT == 1200


def test_split_guard_strictly_below_outer_guard():
    assert "timeout=1800" in inspect.getsource(qa._run)
    assert qa.STATUS_PART_TIMEOUT < 1800


def test_both_split_gates_use_the_per_run_guard():
    by_name = dict(qa.GATES)
    assert by_name["readme-claim-counts"].part == "counts"
    assert by_name["readme-claim-coverage"].part == "coverage"
    # Each half is capped by STATUS_PART_TIMEOUT itself, separately —
    # there is no shared budget and no other timeout in the gate.
    source = inspect.getsource(qa._status_part_gate)
    assert "timeout=STATUS_PART_TIMEOUT" in source
    assert source.count("timeout=") == 1


def test_main_and_workflow_carry_no_other_timeout():
    assert "timeout" not in inspect.getsource(qa.main)
    text = (REPO_ROOT / ".github" / "workflows" / "test.yml").read_text(
        encoding="utf-8")
    assert "timeout-minutes" not in text


def test_decision_amendment_recorded_with_measurements():
    text = (REPO_ROOT / "docs" / "round-27-protocol.md").read_text(
        encoding="utf-8")
    assert "### 2026-12-11 — §27.1:" in text
    assert "431.03s" in text
    assert "1213.11s" in text
    assert "298.56s" in text
    assert "Decision: **RAISE**" in text
    assert "SPLIT FURTHER: **unavailable**" in text
    assert "New watch threshold" in text
