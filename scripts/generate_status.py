"""Round 3 status generator (pytest repos). Counts real test results,
never a typed constant.

Usage: python3 scripts/generate_status.py [--root REPO_ROOT]
Writes status.json next to the repo root: tests_passed/tests_total
parsed from an actual pytest run, version read from pyproject.toml
when the repo has one, coverage measured with coverage.py when it is
installed (otherwise coverage_percent is null and labelled TO VERIFY --
never guessed).

The counted run is the PR-CI fast suite (`-m "not slow"`): tests
with the `slow` marker (full walk-forward evaluations, minutes
each) are excluded, and their count is recorded separately as
slow_tests_total, so tests_total + slow_tests_total is the whole
collected suite. The nightly workflow runs the slow tests
(ops/ready-for-browser/nightly-slow-tests.yml, staged, not
deployed).

`--only counts` runs only the plain pytest run (plus the slow count)
and writes status.json with coverage_percent null and
`"coverage_pending": true`; `--only coverage` runs only the coverage
pytest run and fills the coverage fields into the status.json the
counts step wrote, refusing loudly if that file is missing or was not
produced by the counts step. The two halves exist because the
readme-claim quality gate runs them as two separate gates (Round 24.1:
one shared 600s hang guard around both runs failed on main itself —
see scripts/qa.py STATUS_PART_TIMEOUT); the default (no --only) still
runs both halves in one process, exactly as before.

`--from-artifact PATH` (Round 28.3 REUSE) writes status.json from a
run artifact recorded by qa.py's tests gate in the same qa.py
invocation — the plain run's counts and the coverage total that gate
already measured — without re-running pytest. The two-step
counts-then-coverage writes and every refusal are identical to the
suite-driven halves; only the source of the numbers differs, and the
numbers still come from live pytest runs in this checkout (the tests
gate's, minutes earlier in the same invocation). Without
`--from-artifact`, behaviour is exactly as before, so standalone
regeneration outside qa.py is unchanged.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python < 3.11: tomllib is stdlib only from 3.11.
    tomllib = None


def _section_value(text, section, key):
    """Strict, section-scoped parse of one ``key = value`` line.

    Only the named [section] is read; returns the raw value string, or
    None when the section or the key is absent. Used by the Python 3.10
    fallback in _pyproject_values (tomllib is stdlib only from 3.11).
    """
    in_section = False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("["):
            in_section = bool(re.match(
                r"\[\s*" + re.escape(section) + r"\s*\]\s*(?:#.*)?$",
                line))
            continue
        if in_section:
            match = re.match(rf"{re.escape(key)}\s*=\s*(.+?)\s*(?:#.*)?$",
                             line)
            if match:
                return match.group(1)
    return None


def _pyproject_values(root):
    """Return (version, coverage fail_under) from pyproject.toml.

    tomllib is stdlib only from Python 3.11. On 3.10 fall back to a
    strict, section-scoped parse of the same file (only the [project]
    version and the [tool.coverage.report] fail_under are read).
    Raises ValueError if either value cannot be found — never silently
    defaults.
    """
    text = (Path(root) / "pyproject.toml").read_text(encoding="utf-8")
    if tomllib is not None:
        proj = tomllib.loads(text)
        return (proj["project"]["version"],
                proj["tool"]["coverage"]["report"]["fail_under"])
    version_raw = _section_value(text, "project", "version")
    fail_under_raw = _section_value(text, "tool.coverage.report",
                                    "fail_under")
    version_match = (re.fullmatch(r'"([^"]+)"', version_raw or "")
                     or re.fullmatch(r"'([^']+)'", version_raw or ""))
    fail_under_match = re.fullmatch(r"(\d+)", fail_under_raw or "")
    if version_match is None or fail_under_match is None:
        raise ValueError(
            "could not read version/fail_under from pyproject.toml "
            "([project] version or [tool.coverage.report] fail_under "
            "missing or malformed)")
    return version_match.group(1), int(fail_under_match.group(1))


def run(cmd, cwd, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    return subprocess.run(cmd, check=False, cwd=cwd, env=e, capture_output=True, text=True)


def pytest_counts(root, test_dir, extra_env=None):
    """Return (passed, total) from a real pytest run, or raise.

    PR CI runs the fast suite only: slow tests (marker `slow`,
    full walk-forward evaluations) are excluded with
    `-m "not slow"` here exactly as in .github/workflows/test.yml
    and scripts/qa.py, so status.json counts the suite PR CI
    actually runs. The slow count is recorded separately by
    slow_test_count() below.
    """
    r = run([sys.executable, "-m", "pytest", test_dir, "-q",
             "-m", "not slow"], cwd=root, env=extra_env)
    out = r.stdout + r.stderr
    m = re.search(r"(\d+) passed", out)
    if not m:
        raise RuntimeError(f"pytest did not report a pass count:\n{out[-2000:]}")
    passed = int(m.group(1))
    f = re.search(r"(\d+) failed", out)
    total = passed + (int(f.group(1)) if f else 0)
    return passed, total


def slow_test_count(root, test_dir):
    """Return how many collected tests carry the `slow` marker.

    Collection only — no test executes, so this is fast. The
    count keeps status.json honest about the whole suite:
    tests_total (fast, run in PR CI) + slow_tests_total (nightly)
    = every collected test.
    """
    r = run([sys.executable, "-m", "pytest", test_dir, "-m", "slow",
             "--collect-only", "-q"], cwd=root)
    out = r.stdout + r.stderr
    if r.returncode != 0:
        raise RuntimeError(f"pytest --collect-only -m slow failed:\\n{out[-2000:]}")
    return len(re.findall(r"::test_", out))


def _base_status(root, repo):
    """The status dict before either run: identity + pyproject values."""
    status = {
        "repo": repo,
        "generated_by": "scripts/generate_status.py (Round 3: pytest run + file reads)",
        "generated_at": date.today().isoformat(),
        "method": "tests counted from a live pytest run in this checkout; "
                  "version read from pyproject.toml when present",
    }
    try:
        version, fail_under = _pyproject_values(root)
        status["version"] = version
        status["coverage_fail_under"] = fail_under
    except (OSError, KeyError, ValueError) as exc:
        status["version"] = None
        status["version_note"] = f"TO VERIFY: could not read pyproject.toml ({exc})"
    return status


def _load_artifact(path):
    """Load and validate a qa.py run artifact (Round 28.3 REUSE).

    The artifact is written by qa.py's tests gate into a temp
    directory in the same qa.py invocation and records that gate's
    own live runs: tests_passed/tests_total parsed from its plain
    run exactly as pytest_counts parses them, slow_tests_total from
    its slow collect-only, and coverage_percent from its coverage
    report. A missing, unreadable, or malformed artifact refuses
    loudly — the status numbers must never fall back to a guess.
    """
    try:
        artifact = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(
            f"status artifact unreadable: {path} ({exc}); run qa.py's "
            "tests gate first, or drop --from-artifact")
    if not isinstance(artifact, dict):
        raise TypeError(
            f"status artifact is not a JSON object: {path}")
    for key in ("tests_passed", "tests_total", "slow_tests_total",
                "coverage_percent"):
        if key not in artifact:
            raise ValueError(
                f"status artifact missing {key}: {path} (the artifact "
                "must come from qa.py's tests gate in this invocation)")
    for key in ("tests_passed", "tests_total", "slow_tests_total"):
        value = artifact[key]
        if (not isinstance(value, int) or isinstance(value, bool)
                or value < 0):
            raise ValueError(
                f"status artifact {key} is not a non-negative integer: "
                f"{value!r} in {path}")
    coverage = artifact["coverage_percent"]
    if coverage is not None and (
            not isinstance(coverage, int) or isinstance(coverage, bool)
            or not 0 <= coverage <= 100):
        raise ValueError(
            f"status artifact coverage_percent is not an integer "
            f"percent or null: {coverage!r} in {path}")
    return artifact


def _counts_part(root, args, status, artifact=None):
    """First half: the plain pytest run plus the slow-test count.

    Writes coverage_percent null with coverage_pending true: the
    coverage half has not run yet, and no reader may mistake the
    null for a measured 0%. With an artifact (Round 28.3 REUSE) the
    counts come from the tests gate's runs in this qa.py invocation
    instead of a fresh plain run; the fields written are identical.
    """
    if artifact is not None:
        passed = artifact["tests_passed"]
        total = artifact["tests_total"]
        slow = artifact["slow_tests_total"]
    else:
        passed, total = pytest_counts(root, args.test_dir,
                                      extra_env={"PYTHONPATH": str(root)})
        slow = slow_test_count(root, args.test_dir)
    status["tests_passed"] = passed
    status["tests_total"] = total
    status["slow_tests_total"] = slow
    status["slow_tests_note"] = (
        "tests with the `slow` marker (full walk-forward evaluations) "
        "are excluded from PR CI and run nightly "
        "(ops/ready-for-browser/nightly-slow-tests.yml, staged, "
        "not deployed); tests_total + slow_tests_total = all "
        "collected tests")
    status["coverage_percent"] = None
    status["coverage_note"] = (
        "not measured by this step: run --only coverage, or run "
        "without --only")
    status["coverage_pending"] = True
    return status


def _coverage_part(root, args, status, artifact=None):
    """Second half: the coverage pytest run plus the coverage report.

    Only fills the coverage fields; the counts fields are carried over
    untouched from the counts half. With an artifact (Round 28.3
    REUSE) the coverage total is the tests gate's coverage report
    from this qa.py invocation; the fields written are identical.
    """
    if artifact is not None:
        if artifact["coverage_percent"] is not None:
            status["coverage_percent"] = artifact["coverage_percent"]
            status["coverage_note"] = "measured by coverage.py in this run"
        else:
            status["coverage_percent"] = None
            status["coverage_note"] = "TO VERIFY: coverage.py not installed or report unparsable"
        status["coverage_pending"] = False
        return status
    run([sys.executable, "-m", "coverage", "run", "-m", "pytest", args.test_dir, "-q",
         "-m", "not slow"],
        cwd=root, env={"PYTHONPATH": str(root)})
    rep = run([sys.executable, "-m", "coverage", "report"], cwd=root)
    m = re.search(r"TOTAL\s+\d+\s+\d+\s+(\d+)%", rep.stdout)
    if m:
        status["coverage_percent"] = int(m.group(1))
        status["coverage_note"] = "measured by coverage.py in this run"
    else:
        status["coverage_percent"] = None
        status["coverage_note"] = "TO VERIFY: coverage.py not installed or report unparsable"
    status["coverage_pending"] = False
    return status


def _load_status_for_coverage(root):
    """Read the counts half's status.json, refusing a missing or stale
    one loudly: a coverage half run over counts from an earlier,
    different tree would publish a mixed status.json, so it fails
    instead of silently merging."""
    path = Path(root) / "status.json"
    if not path.exists():
        raise ValueError(
            "status.json missing: run --only counts first, then "
            "--only coverage in the same checkout")
    status = json.loads(path.read_text(encoding="utf-8"))
    if status.get("tests_passed") is None:
        raise ValueError(
            "status.json has no tests_passed: run --only counts first, "
            "then --only coverage in the same checkout")
    if status.get("coverage_pending") is not True:
        raise ValueError(
            "status.json coverage_pending is not true: it was not "
            "produced by --only counts (a completed status.json must "
            "not be re-covered, or the counts in it would be stale)")
    return status


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--test-dir", default="tests")
    ap.add_argument("--repo", required=True)
    ap.add_argument("--extra", default="{}",
                    help="JSON object of extra status fields computed by the caller (unused here)")
    ap.add_argument("--only", default=None, choices=["counts", "coverage"],
                    help="run one half only: 'counts' (plain pytest run + "
                    "slow count) or 'coverage' (coverage pytest run into "
                    "the status.json the counts half wrote); default runs "
                    "both halves, as before")
    ap.add_argument("--from-artifact", default=None,
                    help="write status.json from a qa.py tests-gate run "
                    "artifact (Round 28.3 REUSE) instead of re-running "
                    "pytest; the counts-then-coverage writes and "
                    "refusals are identical to the suite-driven halves")
    args = ap.parse_args(argv)
    root = Path(args.root)
    artifact = (_load_artifact(args.from_artifact)
                if args.from_artifact else None)
    if args.only == "coverage":
        status = _coverage_part(root, args,
                                _load_status_for_coverage(root), artifact)
    else:
        status = _counts_part(root, args, _base_status(root, args.repo),
                              artifact)
        if args.only is None:
            status = _coverage_part(root, args, status, artifact)
    (root / "status.json").write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(status, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
