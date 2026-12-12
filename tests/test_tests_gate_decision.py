"""Tests for the Round 26.1 tests-gate decision (protocol §26.1).

Protocol audit correction 1 retired the "gate total vs 1200s" framing:
scripts/qa.py `_run` gives EVERY gate's subprocess call its own
timeout (1200s at the M3 base, raised to 1800s by the Round 26.1
decision), `gate_tests` calls `_run` four times since Round 28.3
(plain pytest, coverage run, coverage report, and the slow
collect-only its REUSE run artifact records; three times before
28.3), `main()` has no global timeout, and
the deployed `.github/workflows/test.yml` carries zero
`timeout-minutes`. The Round 26.1 decision (RAISE — recorded in the
dated §26.1 M3 amendment in docs/round-26-protocol.md) rests on
those per-call margins. These tests pin the guard structure the
decision rests on, so a future change to any guard fails loudly
here first instead of silently moving the decision's premises.
"""
import inspect
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import qa


def test_run_timeout_is_per_call_1800():
    # Every gate's subprocess call carries its own 1800s hang guard
    # (raised from 1200s by the Round 26.1 decision: the coverage
    # run measured 922s / 901s wall against the 900s threshold).
    assert "timeout=1800" in inspect.getsource(qa._run)


def test_main_has_no_global_timeout():
    # No timeout anywhere in main(): gates run sequentially, fail-fast,
    # and only the per-call _run guard (and the split gates' own
    # per-run guard, 900s then, 1200s since Round 27.1) can time a
    # gate out.
    assert "timeout" not in inspect.getsource(qa.main)


def test_status_part_timeout_is_1200_below_outer():
    # Updated deliberately in Round 27.1: the split guard was raised
    # 900s -> 1200s by the §27.1 decision (coverage half 1213.11s
    # local, CI slow-day estimate ~840s — see
    # tests/test_split_guard_decision.py). The 26.1 pin of 900 was
    # correct for its round; it is superseded, not silently moved.
    assert qa.STATUS_PART_TIMEOUT == 1200
    assert qa.STATUS_PART_TIMEOUT < 1800


class _Proc:
    def __init__(self, returncode=0, stdout=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = ""


def _fake_run_factory(calls):
    def fake_run(cmd, cwd=None):
        calls.append(list(cmd))
        if cmd[-1] == "report":
            return _Proc(0, "Name    Stmts   Miss  Cover\n"
                         "TOTAL     100      8    92%\n")
        if "--collect-only" in cmd:
            # Round 28.3: gate_tests records the slow count for its
            # run artifact via the same collect-only generate_status
            # uses.
            return _Proc(0, "tests/test_tiny.py::test_slow_double\n"
                         "1/3 tests collected (2 deselected) in 0.10s")
        return _Proc(0, "2138 passed, 1 skipped, 8 deselected in 200.00s")
    return fake_run


def _exe_name(part):
    """Executable name without directory or suffix: _tool() resolves
    the binary (a bare name locally, a full path on CI runners, and
    a .exe on Windows), so compare the stem, never the raw string."""
    return Path(part).stem


def test_gate_tests_makes_exactly_four_run_calls(monkeypatch):
    # Updated deliberately in Round 28.3 (REUSE, protocol §28.3):
    # gate_tests now makes a fourth _run call — the slow
    # collect-only whose count its run artifact records so the
    # split status gates need not re-run any suite. The 26.1 pin of
    # three calls was correct for its round; the structure changed
    # by the pre-registered REUSE decision, and the guard values
    # the 26.1 decision rests on (per-call 1800s) are unchanged.
    calls = []
    monkeypatch.setattr(qa, "_run", _fake_run_factory(calls))
    monkeypatch.setattr(qa, "_STATUS_ARTIFACT", None)
    assert qa.gate_tests(None) == 0
    assert len(calls) == 4
    # 1: plain pytest, fast suite only. Assert on the executable
    # stem and the argument tail, never the resolved path.
    assert calls[0][-4:] == ["tests/", "-q", "-m", "not slow"]
    assert _exe_name(calls[0][-5]) == "pytest"
    assert "coverage" not in " ".join(calls[0])
    # 2: coverage run of the same fast suite.
    assert calls[1][-7:] == ["run", "-m", "pytest", "tests/", "-q",
                             "-m", "not slow"]
    assert _exe_name(calls[1][-8]) == "coverage"
    # 3: coverage report only (seconds-scale, no test run).
    assert calls[2][-1:] == ["report"]
    assert _exe_name(calls[2][-2]) == "coverage"
    # 4: slow collect-only for the run artifact (Round 28.3): no
    # test executes, and the artifact is recorded for the split
    # status gates.
    assert calls[3][-5:] == ["tests/", "-m", "slow",
                             "--collect-only", "-q"]
    assert _exe_name(calls[3][-6]) == "pytest"
    assert qa._STATUS_ARTIFACT is not None


def test_gate_tests_fails_if_plain_run_fails(monkeypatch):
    calls = []

    def fake_run(cmd, cwd=None):
        calls.append(list(cmd))
        return _Proc(1, "1 failed")
    monkeypatch.setattr(qa, "_run", fake_run)
    assert qa.gate_tests(None) == 1
    assert len(calls) == 1


def test_gate_tests_fails_if_coverage_run_fails(monkeypatch):
    calls = []

    def fake_run(cmd, cwd=None):
        calls.append(list(cmd))
        # The coverage binary may be a full path on CI runners (and
        # a .exe on Windows); match it by stem, never by exact
        # element.
        if (any(_exe_name(part) == "coverage" for part in cmd)
                and "run" in cmd):
            return _Proc(1, "coverage run failed")
        return _Proc(0, "2138 passed in 200.00s")
    monkeypatch.setattr(qa, "_run", fake_run)
    assert qa.gate_tests(None) == 1
    assert len(calls) == 2


def test_split_readme_claim_gates_pinned():
    by_name = dict(qa.GATES)
    assert by_name["readme-claim-counts"].part == "counts"
    assert by_name["readme-claim-coverage"].part == "coverage"
    # Each split gate runs one generate_status.py half under its own
    # per-run guard (1200s since Round 27.1) — not the outer 1800s.
    assert "timeout=STATUS_PART_TIMEOUT" in inspect.getsource(
        qa._status_part_gate)


def test_workflow_carries_no_timeout_minutes():
    text = (REPO_ROOT / ".github" / "workflows" / "test.yml").read_text(
        encoding="utf-8")
    assert "timeout-minutes" not in text
    # The quality job runs the single qa.py entry point, nothing else.
    assert "python scripts/qa.py" in text


def test_decision_amendment_recorded():
    text = (REPO_ROOT / "docs" / "round-26-protocol.md").read_text(
        encoding="utf-8")
    assert "### 2026-12-11 — §26.1 M3:" in text
    assert "Decision: RAISE" in text
    assert "watch threshold" in text.lower()
