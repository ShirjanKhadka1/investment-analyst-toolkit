"""Tests for the Round 24.1 quality-guard split (protocol §24.1).

The 600s hang guard in scripts/qa_readme.py failed on main itself because
scripts/generate_status.py runs the suite twice (plain + under coverage)
inside one 600s budget. The fix splits the generation into two qa.py
gates, one pytest run each, each under its own per-run hang guard
(STATUS_PART_TIMEOUT: 900s in 24.1, raised to 1200s in 27.1 when the
coverage half measured 1213.11s local and the CI slow-day estimate
reached ~840s), with the outer per-gate guard in qa.py raised to
1200s in 24.1 and to 1800s in 26.1 (the coverage run measured 922s /
901s wall against the 900s threshold). These tests pin only the guard
run one pytest run, the coverage half refuses a missing or stale
counts half, the default run is unchanged, and the guard values are as
documented with the inner below the outer.
"""
import importlib.util
import json
import textwrap
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
COVERAGE_AVAILABLE = importlib.util.find_spec("coverage") is not None


def _load_script(name):
    spec = importlib.util.spec_from_file_location(
        f"{name}_under_test", REPO_ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gen = _load_script("generate_status")
qa = _load_script("qa")
qa_readme = _load_script("qa_readme")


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
    # tiny_mod lives beside the tests so both the plain run (PYTHONPATH)
    # and qa_readme's collect-only step (no PYTHONPATH) can import it:
    # pytest inserts the test file's directory into sys.path.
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
    (root / "README.md").write_text("# Fake repo\n", encoding="utf-8")
    # qa_readme.py invokes these scripts by relative path with cwd=root,
    # so the fake repo carries copies of the real ones.
    scripts = root / "scripts"
    scripts.mkdir()
    for name in ("generate_status.py", "check_numbers.py"):
        (scripts / name).write_text(
            (REPO_ROOT / "scripts" / name).read_text(encoding="utf-8"),
            encoding="utf-8")
    return root


def _status(root):
    return json.loads((root / "status.json").read_text(encoding="utf-8"))


def test_only_counts_writes_counts_without_coverage(tmp_path):
    root = _fake_repo(tmp_path)
    assert gen.main(["--root", str(root), "--repo", "fake-repo",
                     "--only", "counts"]) == 0
    status = _status(root)
    assert status["tests_passed"] == 2
    assert status["tests_total"] == 2
    assert status["slow_tests_total"] == 1
    assert status["coverage_percent"] is None
    assert status["coverage_pending"] is True
    # The counts half runs the plain pytest only: no coverage data file.
    assert not (root / ".coverage").exists()


@pytest.mark.skipif(not COVERAGE_AVAILABLE, reason="coverage not installed")
def test_only_coverage_fills_coverage_after_counts(tmp_path):
    root = _fake_repo(tmp_path)
    assert gen.main(["--root", str(root), "--repo", "fake-repo",
                     "--only", "counts"]) == 0
    assert gen.main(["--root", str(root), "--repo", "fake-repo",
                     "--only", "coverage"]) == 0
    status = _status(root)
    assert status["tests_passed"] == 2
    assert status["tests_total"] == 2
    assert status["slow_tests_total"] == 1
    assert isinstance(status["coverage_percent"], int)
    assert 0 <= status["coverage_percent"] <= 100
    assert status["coverage_pending"] is False


def test_only_coverage_without_prior_counts_fails_loudly(tmp_path):
    root = _fake_repo(tmp_path)
    with pytest.raises(ValueError, match="status.json missing"):
        gen.main(["--root", str(root), "--repo", "fake-repo",
                  "--only", "coverage"])
    assert not (root / "status.json").exists()


def test_only_coverage_on_completed_status_fails_loudly(tmp_path):
    root = _fake_repo(tmp_path)
    assert gen.main(["--root", str(root), "--repo", "fake-repo",
                     "--only", "counts"]) == 0
    status = _status(root)
    status["coverage_pending"] = False
    status["coverage_percent"] = 100
    (root / "status.json").write_text(json.dumps(status), encoding="utf-8")
    with pytest.raises(ValueError, match="coverage_pending"):
        gen.main(["--root", str(root), "--repo", "fake-repo",
                  "--only", "coverage"])


def test_only_coverage_on_pending_status_without_counts_fails(tmp_path):
    root = _fake_repo(tmp_path)
    (root / "status.json").write_text(json.dumps(
        {"coverage_pending": True}), encoding="utf-8")
    with pytest.raises(ValueError, match="tests_passed"):
        gen.main(["--root", str(root), "--repo", "fake-repo",
                  "--only", "coverage"])


@pytest.mark.skipif(not COVERAGE_AVAILABLE, reason="coverage not installed")
def test_default_run_is_unchanged(tmp_path):
    root = _fake_repo(tmp_path)
    assert gen.main(["--root", str(root), "--repo", "fake-repo"]) == 0
    status = _status(root)
    assert status["tests_passed"] == 2
    assert status["tests_total"] == 2
    assert status["slow_tests_total"] == 1
    assert isinstance(status["coverage_percent"], int)
    assert status["coverage_pending"] is False


def test_guard_values_are_as_documented():
    import inspect

    # Per-run (inner) hang guard: 1200s since Round 27.1 (900s in
    # 24.1; raised by the §27.1 RAISE decision), below the outer guard.
    assert qa.STATUS_PART_TIMEOUT == 1200
    assert "timeout=1800" in inspect.getsource(qa._run)
    assert qa.STATUS_PART_TIMEOUT < 1800
    # The readme-claim check steps keep their own 600s guard.
    assert "timeout=600" in inspect.getsource(qa_readme.run)


def test_split_gates_registered_in_order():
    names = [name for name, _gate in qa.GATES]
    assert len(names) == 17
    assert names.index("readme-claim-counts") < names.index(
        "readme-claim-coverage")
    assert names.index("readme-claim-coverage") < names.index("readme-claim")
    assert names.index("readme-claim") == names.index(
        "readme-claim-coverage") + 1
    by_name = dict(qa.GATES)
    assert by_name["readme-claim-counts"].part == "counts"
    assert by_name["readme-claim-coverage"].part == "coverage"
    # The check gate itself runs no pytest run.
    assert not hasattr(by_name["readme-claim"], "part")


def test_qa_readme_skip_generate_refuses_pending_status(tmp_path):
    root = _fake_repo(tmp_path)
    (root / "status.json").write_text(json.dumps(
        {"tests_passed": 2, "tests_total": 2, "coverage_percent": None,
         "coverage_pending": True}), encoding="utf-8")
    assert qa_readme.main(["--root", str(root),
                           "--skip-generate"]) == 1


def test_qa_readme_skip_generate_refuses_missing_status(tmp_path):
    root = _fake_repo(tmp_path)
    assert qa_readme.main(["--root", str(root),
                           "--skip-generate"]) == 1


def test_qa_readme_skip_generate_checks_complete_status(tmp_path):
    root = _fake_repo(tmp_path)
    (root / "status.json").write_text(json.dumps(
        {"repo": "fake-repo", "version": "0.1.0", "tests_passed": 2,
         "tests_total": 2, "coverage_percent": 100,
         "coverage_fail_under": 80, "generated_by": "test",
         "generated_at": "2026-12-10", "coverage_pending": False}),
        encoding="utf-8")
    assert qa_readme.main(["--root", str(root),
                           "--skip-generate"]) == 0


def test_qa_readme_still_regenerates_by_default(tmp_path):
    # Direct invocation without --skip-generate keeps the old behaviour:
    # it regenerates status.json from a live run.
    root = _fake_repo(tmp_path)
    assert qa_readme.main(["--root", str(root)]) == 0
    status = _status(root)
    assert status["tests_passed"] == 2
    assert status["tests_total"] == 2
