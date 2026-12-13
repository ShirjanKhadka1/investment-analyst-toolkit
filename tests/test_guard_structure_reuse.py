"""Tests for the Round 28.3 guard-structure decision (protocol §28.3).

Round 27 measured the duplicated suites: one qa.py invocation ran
two plain runs and two coverage runs, and the duplicated second
coverage run timed out at the 1200s per-run guard twice in CI
(runs 48941191774 attempt 1, 48885619454 attempt 1; both job logs
show readme-claim-coverage TimeoutExpired after 1200 seconds with
every earlier gate passing). Round 28.3 measured on the Round 27
main base, local, sequential, uncontended: counts half 535.45s,
coverage half 1524.28s (over the 1200s guard on that slow local
day), gate_tests plain 556.52s, gate_tests coverage 1528.55s —
the status halves re-ran the suites gate_tests had already run
(a first measurement pass was contaminated by a full tmpfs
failing 142 tests with ENOSPC; it was cleared and the measurements
re-taken clean — see the §28.3 amendment). The pre-registered
decision is REUSE: within one qa.py invocation the split status
gates consume a run artifact recorded by gate_tests instead of
re-running the suites. These tests pin the artifact mode, its
byte-identity with the suite-driven status.json, the standalone
fallback, and the unchanged guard values.
"""
import importlib.util
import inspect
import json
import textwrap
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
COVERAGE_AVAILABLE = importlib.util.find_spec("coverage") is not None


def _load_script(name):
    spec = importlib.util.spec_from_file_location(
        f"{name}_under_test_283", REPO_ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gen = _load_script("generate_status")
qa = _load_script("qa")


def _fake_repo(tmp_path):
    """A minimal repo with a 2-fast + 1-slow suite and a tiny module."""
    root = tmp_path / "fake"
    (root / "tests").mkdir(parents=True)
    (root / "pyproject.toml").write_text(textwrap.dedent("""\
        [project]
        version = "0.1.0"

        [tool.coverage.report]
        fail_under = 80

        [tool.pytest.ini_options]
        markers = ["slow: full walk-forward evaluations"]
        """), encoding="utf-8")
    (root / "tests" / "tiny_mod.py").write_text(textwrap.dedent("""\
        def double(n):
            return n * 2
        """), encoding="utf-8")
    (root / "tests" / "test_tiny.py").write_text(textwrap.dedent("""\
        import pytest

        from tiny_mod import double


        def test_double():
            assert double(21) == 42


        def test_double_zero():
            assert double(0) == 0


        @pytest.mark.slow
        def test_slow_double():
            assert double(100) == 200
        """), encoding="utf-8")
    return root


def _status_bytes(root):
    return (root / "status.json").read_bytes()


def _without_generated_at(raw):
    return b"\n".join(
        line for line in raw.split(b"\n")
        if not line.strip().startswith(b'"generated_at"'))


@pytest.mark.skipif(not COVERAGE_AVAILABLE, reason="coverage not installed")
def test_artifact_status_byte_identical_to_suite_status(tmp_path):
    # Condition (b) of the §28.3 REUSE rule, on a fake repo: the
    # artifact-driven status.json equals the suite-driven one byte
    # for byte except generated_at.
    root = _fake_repo(tmp_path)
    assert gen.main(["--root", str(root), "--repo", "fake-repo"]) == 0
    suite_bytes = _status_bytes(root)
    suite = json.loads(suite_bytes)
    artifact = tmp_path / "status-artifact.json"
    artifact.write_text(json.dumps({
        "tests_passed": suite["tests_passed"],
        "tests_total": suite["tests_total"],
        "tests_skipped": 0,
        "slow_deselected": suite["slow_tests_total"],
        "slow_tests_total": suite["slow_tests_total"],
        "coverage_percent": suite["coverage_percent"],
    }), encoding="utf-8")
    (root / "status.json").unlink()
    assert gen.main(["--root", str(root), "--repo", "fake-repo",
                     "--only", "counts",
                     "--from-artifact", str(artifact)]) == 0
    pending = json.loads(_status_bytes(root))
    assert pending["coverage_percent"] is None
    assert pending["coverage_pending"] is True
    assert gen.main(["--root", str(root), "--repo", "fake-repo",
                     "--only", "coverage",
                     "--from-artifact", str(artifact)]) == 0
    artifact_bytes = _status_bytes(root)
    assert _without_generated_at(artifact_bytes) == \
        _without_generated_at(suite_bytes)


def test_artifact_mode_runs_no_pytest(tmp_path, monkeypatch):
    # The artifact mode writes status.json without re-running pytest:
    # gen.run (every subprocess generate_status.py makes) is rigged
    # to raise, and both halves still succeed.
    root = _fake_repo(tmp_path)
    artifact = tmp_path / "status-artifact.json"
    artifact.write_text(json.dumps({
        "tests_passed": 2, "tests_total": 2, "tests_skipped": 0,
        "slow_deselected": 1, "slow_tests_total": 1,
        "coverage_percent": 100,
    }), encoding="utf-8")

    def forbidden_run(*_args, **_kwargs):
        raise AssertionError("artifact mode ran a subprocess")

    monkeypatch.setattr(gen, "run", forbidden_run)
    assert gen.main(["--root", str(root), "--repo", "fake-repo",
                     "--only", "counts",
                     "--from-artifact", str(artifact)]) == 0
    assert gen.main(["--root", str(root), "--repo", "fake-repo",
                     "--only", "coverage",
                     "--from-artifact", str(artifact)]) == 0
    status = json.loads(_status_bytes(root))
    assert status["tests_passed"] == 2
    assert status["slow_tests_total"] == 1
    assert status["coverage_percent"] == 100
    assert status["coverage_pending"] is False


def test_artifact_mode_default_run_both_halves(tmp_path, monkeypatch):
    root = _fake_repo(tmp_path)
    artifact = tmp_path / "status-artifact.json"
    artifact.write_text(json.dumps({
        "tests_passed": 2, "tests_total": 2, "slow_tests_total": 1,
        "coverage_percent": 97,
    }), encoding="utf-8")

    def forbidden_run(*_args, **_kwargs):
        raise AssertionError("subprocess in artifact mode")

    monkeypatch.setattr(gen, "run", forbidden_run)
    assert gen.main(["--root", str(root), "--repo", "fake-repo",
                     "--from-artifact", str(artifact)]) == 0
    status = json.loads(_status_bytes(root))
    assert status["coverage_percent"] == 97
    assert status["coverage_pending"] is False


def test_artifact_missing_fields_refused_loudly(tmp_path):
    root = _fake_repo(tmp_path)
    artifact = tmp_path / "status-artifact.json"
    artifact.write_text(json.dumps({"tests_passed": 2}),
                        encoding="utf-8")
    with pytest.raises(ValueError, match="artifact"):
        gen.main(["--root", str(root), "--repo", "fake-repo",
                  "--only", "counts",
                  "--from-artifact", str(artifact)])


def test_artifact_coverage_without_counts_refused(tmp_path):
    # The coverage half's stale-status refusal applies in artifact
    # mode exactly as in suite mode.
    root = _fake_repo(tmp_path)
    artifact = tmp_path / "status-artifact.json"
    artifact.write_text(json.dumps({
        "tests_passed": 2, "tests_total": 2, "slow_tests_total": 1,
        "coverage_percent": 100,
    }), encoding="utf-8")
    with pytest.raises(ValueError, match="status.json missing"):
        gen.main(["--root", str(root), "--repo", "fake-repo",
                  "--only", "coverage",
                  "--from-artifact", str(artifact)])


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
            return _Proc(0, "tests/test_tiny.py::test_slow_double\n"
                         "1/3 tests collected (2 deselected) in 0.10s")
        return _Proc(0, "2138 passed, 1 skipped, 8 deselected in 200.00s")
    return fake_run


def test_gate_tests_writes_artifact_outside_tree(monkeypatch):
    calls = []
    monkeypatch.setattr(qa, "_run", _fake_run_factory(calls))
    monkeypatch.setattr(qa, "_STATUS_ARTIFACT", None)
    assert qa.gate_tests(None) == 0
    artifact_path = qa._STATUS_ARTIFACT
    assert artifact_path is not None
    # Condition (d): the artifact lives in a temp directory outside
    # the repo tree, so it is never committed and no tree scan (the
    # secrets gate scans tree + history) can trip on it.
    assert REPO_ROOT not in artifact_path.parents
    artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
    assert artifact["tests_passed"] == 2138
    assert artifact["tests_total"] == 2138
    assert artifact["tests_skipped"] == 1
    assert artifact["slow_deselected"] == 8
    assert artifact["slow_tests_total"] == 1
    assert artifact["coverage_percent"] == 92


def test_gate_tests_writes_no_artifact_on_failure(monkeypatch):
    monkeypatch.setattr(qa, "_run",
                        lambda cmd, cwd=None: _Proc(1, "1 failed"))
    monkeypatch.setattr(qa, "_STATUS_ARTIFACT", None)
    assert qa.gate_tests(None) == 1
    assert qa._STATUS_ARTIFACT is None


def test_split_gate_passes_artifact_when_present(monkeypatch, tmp_path):
    artifact = tmp_path / "status-artifact.json"
    artifact.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(qa, "_STATUS_ARTIFACT", artifact)
    captured = {}

    def fake_run(cmd, cwd=None, capture_output=None, text=None,
                 check=None, timeout=None):
        captured["cmd"] = list(cmd)
        captured["timeout"] = timeout
        return _Proc(0)

    monkeypatch.setattr(qa.subprocess, "run", fake_run)
    gate = qa._status_part_gate("counts")
    assert gate(None) == 0
    assert "--from-artifact" in captured["cmd"]
    assert str(artifact) in captured["cmd"]
    assert captured["timeout"] == qa.STATUS_PART_TIMEOUT


def test_split_gate_falls_back_without_artifact(monkeypatch):
    # Standalone invocation (e.g. --only readme-claim-coverage): no
    # artifact in this invocation, so the gate runs today's
    # suite-running command unchanged.
    monkeypatch.setattr(qa, "_STATUS_ARTIFACT", None)
    captured = {}

    def fake_run(cmd, cwd=None, capture_output=None, text=None,
                 check=None, timeout=None):
        captured["cmd"] = list(cmd)
        captured["timeout"] = timeout
        return _Proc(0)

    monkeypatch.setattr(qa.subprocess, "run", fake_run)
    gate = qa._status_part_gate("coverage")
    assert gate(None) == 0
    assert "--from-artifact" not in captured["cmd"]
    assert captured["cmd"][-2:] == ["--only", "coverage"]
    assert captured["timeout"] == qa.STATUS_PART_TIMEOUT


def test_guard_values_unchanged_by_reuse():
    # REUSE changes structure, never a guard value (protocol §28.3).
    assert qa.STATUS_PART_TIMEOUT == 1200
    assert "timeout=1800" in inspect.getsource(qa._run)
    assert qa.STATUS_PART_TIMEOUT < 1800
    source = inspect.getsource(qa._status_part_gate)
    assert "timeout=STATUS_PART_TIMEOUT" in source
    assert source.count("timeout=") == 1


def test_decision_amendment_recorded_with_measurements():
    text = (REPO_ROOT / "docs" / "round-28-protocol.md").read_text(
        encoding="utf-8")
    assert "### 2026-12-12 — §28.3:" in text
    assert "535.45s" in text
    assert "1524.28s" in text
    assert "1528.55s" in text
    assert "48941191774" in text
    assert "48885619454" in text
    assert "Decision: **REUSE**" in text
    assert "New watch threshold" in text
