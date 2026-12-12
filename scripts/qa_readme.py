"""README-claim check (Phase 4 quality gate): every number in the README
must match the output of the script that generates it.

Stdlib only. Runs, in order:
1. scripts/generate_status.py — regenerates status.json from a live
   pytest run (never a typed constant), then
2. scripts/check_numbers.py — fails if any checked prose count in
   README.md disagrees with status.json, and
3. per-file test counts: every "tests/<file>.py (N tests)" claim in
   README.md is compared against a real `pytest --collect-only` count
   for that file.

This is the gate that prevents the stale "ruff clean" class of error
from recurring: a number may only change when the generator re-runs.

Regeneration normally happens here, but in `scripts/qa.py` the
readme-claim generation is split across two earlier gates
(readme-claim-counts and readme-claim-coverage, Round 24.1: the two
pytest runs inside generate_status.py no longer share one 600s
budget); `qa.py` then calls this script with --skip-generate, and
this script refuses a status.json that those gates did not complete
(coverage still pending) instead of checking a half-generated file.
Since Round 28.3 (REUSE) those two gates consume the tests gate's
run artifact within one qa.py invocation instead of re-running the
suites; the status.json they complete is identical either way, and
this script's direct (regenerating) path is unchanged.

Usage: python3 scripts/qa_readme.py [--root REPO_ROOT] [--skip-generate]
Exit 0 only when the generator runs, the number check passes, and
every per-file count matches.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = "investment-analyst-toolkit"
# "tests/<file>.py (N tests)" and "tests/<file>.py`, N tests" forms.
PER_FILE = re.compile(r"tests/(test_[A-Za-z0-9_]+\.py)[` ]+(?:\(|, )(\d+) tests")


def run(cmd, root):
    # 600s hang guard for the check steps (check_numbers.py and the
    # collect-only run below, both seconds-scale). The status
    # regeneration this used to guard moved to the qa.py split gates
    # (readme-claim-counts / readme-claim-coverage), each with its
    # own 1200s per-run guard (900s in
    # Round 24.1, raised in Round 27.1) — see scripts/qa.py STATUS_PART_TIMEOUT
    # (Round 24.1: one shared 600s budget around both pytest runs
    # failed on main itself). Since Round 28.3 REUSE the split gates
    # consume the tests gate's run artifact within one qa.py
    # invocation; the 1200s guard now bounds only standalone halves
    # and is unchanged.
    return subprocess.run(cmd, cwd=root, capture_output=True, text=True,
                          check=False, timeout=600)


def collect_counts(root):
    # Deliberately UNFILTERED (no `-m "not slow"`): collection is
    # fast (no test executes) and the README per-file counts name
    # every test in the file, slow ones included. Only the executed
    # runs (generate_status.py, qa.py) exclude slow tests.
    proc = run([sys.executable, "-m", "pytest", "tests/", "--collect-only",
                "-q"], root)
    if proc.returncode != 0:
        raise RuntimeError("pytest --collect-only failed:\n"
                           + (proc.stdout + proc.stderr)[-2000:])
    counts = {}
    for line in proc.stdout.splitlines():
        match = re.match(r"tests/(test_[A-Za-z0-9_]+\.py)::", line)
        if match:
            counts[match.group(1)] = counts.get(match.group(1), 0) + 1
    return counts


def _check_completed_status(root):
    """For --skip-generate: refuse a status.json the split gates did
    not complete. Returns an error string, or None when the status is
    a completed one (both halves ran in this checkout)."""
    path = root / "status.json"
    if not path.exists():
        return (f"{path} missing: run the readme-claim-counts and "
                "readme-claim-coverage gates first")
    status = json.loads(path.read_text(encoding="utf-8"))
    if status.get("tests_passed") is None:
        return ("status.json has no tests_passed: run the "
                "readme-claim-counts gate first")
    if status.get("coverage_pending") is not False:
        return ("status.json coverage is still pending: run the "
                "readme-claim-coverage gate first (a half-generated "
                "status must not be checked)")
    if status.get("coverage_percent") is None:
        return ("status.json coverage_percent is null: run the "
                "readme-claim-coverage gate first")
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",
                        default=str(Path(__file__).resolve().parent.parent))
    parser.add_argument("--skip-generate", action="store_true",
                        help="do not regenerate status.json: check the "
                        "one the readme-claim-counts/coverage gates "
                        "wrote (refused unless both halves ran)")
    args = parser.parse_args(argv)
    root = Path(args.root)
    errors = []

    if args.skip_generate:
        problem = _check_completed_status(root)
        if problem is not None:
            print(f"FAIL: {problem}")
            return 1
        status = json.loads((root / "status.json").read_text(
            encoding="utf-8"))
        print(f"status.json from the split gates: "
              f"{status.get('tests_passed')}/"
              f"{status.get('tests_total')} tests, "
              f"coverage {status.get('coverage_percent')}%")
    else:
        gen = run([sys.executable, "scripts/generate_status.py", "--root",
                   str(root), "--repo", REPO], root)
        if gen.returncode != 0:
            print(gen.stdout[-2000:])
            print(gen.stderr[-2000:])
            errors.append("generate_status.py failed; status.json is stale")
        else:
            status = json.loads((root / "status.json").read_text(encoding="utf-8"))
            print(f"status.json regenerated: {status.get('tests_passed')}/"
                  f"{status.get('tests_total')} tests, "
                  f"coverage {status.get('coverage_percent')}%")

    check = run([sys.executable, "scripts/check_numbers.py", "--root",
                 str(root)], root)
    print(check.stdout.strip())
    if check.returncode != 0:
        errors.append("check_numbers.py failed (see above)")

    try:
        counts = collect_counts(root)
    except RuntimeError as exc:
        errors.append(str(exc))
        counts = {}
    readme = (root / "README.md").read_text(encoding="utf-8")
    claimed = {}
    for match in PER_FILE.finditer(readme):
        claimed[match.group(1)] = int(match.group(2))
    for name, want in sorted(claimed.items()):
        got = counts.get(name)
        if got is None:
            errors.append(f"README claims {name} ({want} tests) but the "
                          f"file has no collected tests")
        elif got != want:
            errors.append(f"README claims {name} has {want} tests; "
                          f"pytest collects {got}")
    if claimed:
        print(f"per-file counts checked: {len(claimed)} files, "
              f"{sum(claimed.values())} tests named in README")

    if errors:
        print("FAIL: README-claim check found drift:")
        for error in errors:
            print(f"  - {error}")
        return 1
    print("PASS: README numbers match the generators (status.json + "
          "per-file pytest counts)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
