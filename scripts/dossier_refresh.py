"""Weekly dossier-refresh step (Round 11, PR 11.3).

Re-runs the dossier + personas team on fresh data, on a schedule
(weekly, Sundays 22:30 UTC — see
``ops/ready-for-browser/dossier-refresh-weekly.yml``, staged, not
deployed; the owner deploys it). Results live on the data branch
(``data/dossier-refresh``) — NEVER on main.

What one run does, in order:
1. Determine ``as_of`` (the last COMPLETE bar — the track
   record's ``_bar_complete`` rule, never an in-progress bar).
   ``--as-of`` overrides the detection (the manual live run and
   the tests use it).
2. Fetch fresh recordings for AAPL + ASML (EDGAR submissions +
   companyfacts + Yahoo closes + SIC peers + peer multiples, via
   the ``scripts/fetch_real_*_dossier.py`` fetchers), the
   market-context recording (``fetch_personas_team_inputs.py``)
   and both headline recordings (``fetch_headlines*.py``,
   derived from the fresh dossier recordings). All five fetchers
   take ``--as-of`` / ``--input`` / ``--output`` / ``--sic-pages-dir``
   so a refresh never rewrites the committed fixtures.
3. Compare the fresh recordings against the existing recording
   for the same ``as_of`` (same dated directory): the fingerprint
   is the set of filing accession numbers dated <= as_of plus the
   last close date, per filer. Identical fingerprints mean no new
   filing and no new close — a clean NO-OP: nothing is written,
   nothing is committed, the reason is logged. A different
   fingerprint re-records the dated directory (a clean re-record,
   never a duplicate row or file).
4. Run the two eval scripts against the fresh recordings
   (``scripts/evaluate_dossier.py`` and
   ``scripts/evaluate_personas_team.py``, with their
   ``--*-fixture`` overrides) and write their outputs into the
   dated directory. Each eval run is classified verdict or
   fault (Round 31, protocol §31.1): a verdict — WIN or
   NO EDGE, with a parseable output file and a consistent
   exit code — is a measurement result, recorded and
   published, and the refresh passes; a fault (no verdict,
   missing or unparseable output, inconsistent exit code, a
   crash) is published with its exact reason and the run
   exits 1 — the failure is recorded, not hidden, and no
   stale or partial eval result is left as a fresh one. The
   eval scripts' standalone exit semantics are unchanged
   (exit 1 on NO EDGE when run directly); the refresh
   consumes verdicts and does not inherit eval exit codes.
5. Write ``refresh-summary.json`` into the dated directory
   (deterministic: no wall-clock timestamps, so a no-op run
   produces no diff).
6. Optionally publish the dated directory to the data branch
   (``--publish``): a git worktree on the branch, with the
   invariant that no file OUTSIDE the current as_of directory
   may change — older recordings are immutable. Commits only
   when the worktree differs; pushes to origin.

Safety (same discipline as the volatility ledger): the runner
seeds its local out dir from the data branch before running, so
prior recordings load; publish() refuses to push unless the
diff touches only the current as_of directory. The runner never
touches a track-record file, never touches ``reports/daily/*``,
never touches main's code. A fetch failure is a failed run with
its reason recorded, not a crash and not a silent skip. A
session state of UNKNOWN (no time-zone database) refuses the
whole run — never guessed.

One deliberate difference from the volatility ledger's publish:
the ledger's data branch was created from main's tip, so it
carries a full copy of main's code tree. This branch is created
``--orphan`` instead — a data branch holds data only.

Stdlib only. Network is used ONLY for the fetches, through the
toolkit's own fetchers. This script is NOT run by CI or by
scripts/qa.py — the CI test (``tests/test_dossier_refresh.py``)
runs ``run_refresh`` in-process with fake fetchers returning the
committed recordings, proving the first run, the SECOND-RUN
no-op, the multi-run and the published-failure paths offline.

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \
      python3 scripts/dossier_refresh.py
          [--out data/dossier-refresh] [--as-of YYYY-MM-DD]
          [--publish-branch data/dossier-refresh] [--publish]
The contact email goes into the SEC User-Agent only; it is never
written to any file.
"""
import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit.connectors import fetch_prices_with_volumes

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
DATA_BRANCH = "data/dossier-refresh"
DEFAULT_OUT = Path("data/dossier-refresh")

# Filer -> (dossier fetch script, headlines fetch script).
FILERS = {
    "AAPL": ("fetch_real_aapl_dossier.py", "fetch_headlines.py"),
    "ASML": ("fetch_real_asml_dossier.py", "fetch_headlines_asml.py"),
}
MARKET_SCRIPT = "fetch_personas_team_inputs.py"
DOSSIER_EVAL = "evaluate_dossier.py"
PERSONAS_EVAL = "evaluate_personas_team.py"

# Recording filename per fetcher name, for a given as_of.
FILENAME = {
    "aapl": "real-aapl-{as_of}.json",
    "asml": "real-asml-{as_of}.json",
    "market": "personas-team-inputs-{as_of}.json",
    "headlines_aapl": "headlines-aapl-{as_of}.json",
    "headlines_asml": "headlines-asml-{as_of}.json",
}


class RefusedRunError(RuntimeError):
    """The run is refused (unknown session state): nothing is logged."""


class FetchError(RuntimeError):
    """A fetch failed: the run fails with its reason recorded."""


def _load_track_record_daily():
    """Load scripts/track_record_daily.py for its _bar_complete.

    The same importlib pattern scripts/volatility_ledger_daily.py
    uses. The module is read, never modified, and its rule is the
    refresh's rule — a copy here would drift.
    """
    path = ROOT / "scripts" / "track_record_daily.py"
    spec = importlib.util.spec_from_file_location(
        "track_record_daily", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _last_complete_bar_date(symbol="AAPL", now=None):
    """The last COMPLETE Yahoo bar date for ``symbol`` (or None).

    Fetches the closes and walks back from the last bar while its
    session has not closed (the track record's _bar_complete).
    Returns None when the session state is UNKNOWN.
    """
    now = now or datetime.now(timezone.utc)
    model = fetch_prices_with_volumes(symbol, kind="stock")
    pairs = sorted((str(d), float(c))
                   for d, c in (model.get("pairs") or []))
    if not pairs:
        return None
    module = _load_track_record_daily()
    for date, _close in reversed(pairs):
        complete = module._bar_complete(symbol, "us", date, now)
        if complete is None:
            return None
        if complete:
            return date
    return None


def _run_script(script, args, env=None):
    """Run a repo script as a subprocess. Returns (exit code, output)."""
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / script)] + [str(a) for a in args],
        capture_output=True, text=True, cwd=str(ROOT), env=env,
        check=False)
    return proc.returncode, proc.stdout + proc.stderr


def _default_fetchers():
    """The real fetchers: each takes (as_of, dated_dir) and returns
    the recording dict it wrote (or raises FetchError)."""
    def _fetch(script, as_of, dated_dir, extra_args=()):
        out_path = dated_dir / FILENAME[
            {"fetch_real_aapl_dossier.py": "aapl",
             "fetch_real_asml_dossier.py": "asml",
             "fetch_personas_team_inputs.py": "market",
             "fetch_headlines.py": "headlines_aapl",
             "fetch_headlines_asml.py": "headlines_asml"}[script]
            ].format(as_of=as_of)
        args = ["--as-of", as_of, "--output", out_path, *extra_args]
        if script in ("fetch_real_aapl_dossier.py",
                      "fetch_real_asml_dossier.py"):
            # Only the dossier fetchers accept --sic-pages-dir; the
            # market/headlines fetchers do not (argparse would fail).
            args += ["--sic-pages-dir", dated_dir]
        code, output = _run_script(script, args)
        if code != 0:
            last = (output.strip().splitlines()[-1]
                    if output.strip() else "no output")
            raise FetchError(f"{script} failed (exit {code}): {last}")
        return json.loads(out_path.read_text(encoding="utf-8"))

    def aapl(as_of, dated_dir):
        return _fetch("fetch_real_aapl_dossier.py", as_of, dated_dir)

    def asml(as_of, dated_dir):
        return _fetch("fetch_real_asml_dossier.py", as_of, dated_dir)

    def market(as_of, dated_dir):
        return _fetch(MARKET_SCRIPT, as_of, dated_dir)

    def headlines_aapl(as_of, dated_dir):
        return _fetch("fetch_headlines.py", as_of, dated_dir,
                      ("--input", dated_dir / FILENAME["aapl"].format(
                          as_of=as_of)))

    def headlines_asml(as_of, dated_dir):
        return _fetch("fetch_headlines_asml.py", as_of, dated_dir,
                      ("--input", dated_dir / FILENAME["asml"].format(
                          as_of=as_of)))

    return {"aapl": aapl, "asml": asml, "market": market,
            "headlines_aapl": headlines_aapl,
            "headlines_asml": headlines_asml}


def _fingerprint(recording):
    """The no-op fingerprint of a dossier recording.

    The set of filing accession numbers dated <= as_of plus the
    last close date. Two recordings with the same fingerprint
    carry the same filings and the same last close — nothing new
    to record. The market/headlines recordings share the same
    as_of, so the dossier fingerprints decide the no-op.
    """
    as_of = recording["as_of"]
    filings = (recording.get("submissions", {})
               .get("filings", {}).get("recent", {}))
    accessions = sorted({
        acc for acc, filed in zip(
            filings.get("accessionNumber", []),
            filings.get("filingDate", []))
        if filed <= as_of
    })
    pairs = recording.get("prices", {}).get("pairs") or []
    last_close = pairs[-1][0] if pairs else None
    return {"as_of": as_of, "accessions": accessions,
            "last_close": last_close}


def _read_fingerprints(directory, as_of):
    """The {AAPL, ASML} fingerprints of a directory's recordings,
    or None when either recording is missing or unreadable."""
    try:
        aapl = json.loads(
            (Path(directory) / FILENAME["aapl"].format(as_of=as_of))
            .read_text(encoding="utf-8"))
        asml = json.loads(
            (Path(directory) / FILENAME["asml"].format(as_of=as_of))
            .read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError, KeyError):
        return None
    return {"AAPL": _fingerprint(aapl), "ASML": _fingerprint(asml)}


def _run_eval(script, args):
    """Run an eval script. Returns (exit code, verdict, output).

    The verdict is the first word(s) of the script's VERDICT line:
    "win" or "no edge" (the personas eval prints a parenthetical
    after the verdict, which is dropped here)."""
    code, output = _run_script(script, args)
    verdict = "unknown"
    for line in output.splitlines():
        if line.startswith("VERDICT:"):
            rest = line.split("VERDICT:", 1)[1].strip()
            if rest.startswith("WIN"):
                verdict = "win"
            elif rest.startswith("NO EDGE"):
                verdict = "no edge"
            else:
                verdict = rest.lower()
            break
    return code, verdict, output


def _classify_eval(code, verdict, output_path):
    """Classify one eval run as ``verdict`` or ``fault`` (§31.1).

    Returns ``(classification, detail)``. A verdict is a
    measurement result: the VERDICT line parsed to ``win`` or
    ``no edge``, the output file exists and parses as JSON,
    and the exit code is consistent with the verdict under the
    evals' standing semantics (0 with win, 1 with no edge).
    Anything else is a fault — the eval produced no
    measurement — and the detail names the measured reason.
    """
    output_path = Path(output_path)
    if verdict not in ("win", "no edge"):
        return "fault", (f"no parseable verdict (parsed "
                         f"{verdict!r}, exit {code})")
    if not output_path.exists():
        return "fault", (f"verdict {verdict!r} but output file "
                         f"{output_path.name} is missing "
                         f"(exit {code})")
    try:
        json.loads(output_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        return "fault", (f"verdict {verdict!r} but output file "
                         f"{output_path.name} does not parse: "
                         f"{exc} (exit {code})")
    consistent = ((code == 0 and verdict == "win")
                  or (code == 1 and verdict == "no edge"))
    if not consistent:
        return "fault", (f"exit code {code} inconsistent with "
                         f"verdict {verdict!r}")
    return "verdict", f"verdict {verdict!r} (exit {code})"


def _write_summary(dated_dir, summary):
    (Path(dated_dir) / "refresh-summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")


def run_refresh(out_dir, as_of=None, fetchers=None, now=None):
    """Run one refresh step. Returns a summary dict.

    ``out_dir`` is the local recordings root (dated
    subdirectories per as_of). ``fetchers`` is an injectable
    ``{name: fn(as_of, dated_dir) -> recording dict}`` mapping
    (the default is the real network fetchers); the CI test
    injects fake fetchers returning the committed recordings.
    ``now`` is the run instant (UTC, default: this moment) — it
    is what the bar-completeness check reads, not ``as_of``.
    All file writes stay under ``out_dir`` — this function never
    touches git or main.

    The fetchers write into a TEMPORARY directory first, never
    straight into the dated directory: the recordings carry a
    wall-clock ``fetched_at``, so writing them on every run would
    change the files even when nothing is new — and the
    SECOND-RUN no-op must leave the dated directory
    byte-identical. Only a recorded / re-recorded run copies the
    fresh files in.
    """
    out_dir = Path(out_dir)
    now = now or datetime.now(timezone.utc)
    fetchers = fetchers or _default_fetchers()
    run_date = now.date().isoformat()

    if as_of is None:
        try:
            as_of = _last_complete_bar_date(now=now)
        except Exception as exc:  # noqa: BLE001 — a failed fetch is
            # a failed run, not a crash.
            return {"as_of": None, "run_date": run_date,
                    "action": "failed",
                    "reason": f"could not determine as_of: {exc}",
                    "dossier_eval": None, "personas_eval": None}
        if as_of is None:
            raise RefusedRunError(
                "session state unknown — cannot tell which bar is "
                "complete. Install the optional tzdata extra "
                "(`pip install -r requirements-tzdata.txt`) and "
                "re-run.")
    dated_dir = out_dir / as_of

    # Phase 1 — fetch everything into a temp dir. A fetch failure
    # is a failed run with its reason recorded in the dated dir.
    with tempfile.TemporaryDirectory(
            prefix="dossier-refresh-fetch-") as tmp:
        tmp_dir = Path(tmp)
        try:
            for name in ("aapl", "asml", "market", "headlines_aapl",
                         "headlines_asml"):
                fetchers[name](as_of, tmp_dir)
        except FetchError as exc:
            dated_dir.mkdir(parents=True, exist_ok=True)
            summary = {"as_of": as_of, "run_date": run_date,
                       "action": "failed", "reason": str(exc),
                       "dossier_eval": None, "personas_eval": None}
            _write_summary(dated_dir, summary)
            return summary
        fresh_prints = _read_fingerprints(tmp_dir, as_of)
        if fresh_prints is None:
            dated_dir.mkdir(parents=True, exist_ok=True)
            summary = {"as_of": as_of, "run_date": run_date,
                       "action": "failed",
                       "reason": ("fetchers did not write readable "
                                  "dossier recordings"),
                       "dossier_eval": None, "personas_eval": None}
            _write_summary(dated_dir, summary)
            return summary

        # No-op check: the same fingerprints as the previous
        # summary for this as_of mean no new filing and no new
        # close. Nothing is written — the dated dir stays
        # byte-identical.
        previous = None
        summary_path = dated_dir / "refresh-summary.json"
        if summary_path.exists():
            try:
                previous = json.loads(
                    summary_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                previous = None
        previous_prints = (previous or {}).get("fingerprints")
        if (previous is not None
                and previous.get("action") in ("recorded", "no-op")
                and previous_prints == fresh_prints):
            return {"as_of": as_of, "run_date": run_date,
                    "action": "no-op",
                    "reason": ("no new filing and no new close since "
                               f"the {as_of} recording"),
                    "fingerprints": fresh_prints,
                    "dossier_eval": previous.get("dossier_eval"),
                    "personas_eval": previous.get("personas_eval")}

        # Recorded / re-record: copy the fresh files in (a
        # re-record replaces the snapshot, never duplicates it).
        dated_dir.mkdir(parents=True, exist_ok=True)
        for path in tmp_dir.iterdir():
            if path.is_file():
                shutil.copy(path, dated_dir / path.name)

    # Phase 2 — run both evals against the fresh recordings
    # and classify each run verdict or fault (§31.1). A
    # verdict (win or no edge) is a measurement result: the
    # refresh records it and passes. A fault fails the run
    # loudly, and no stale or partial eval file is left in
    # the dated directory as a fresh result.
    dossier_output = dated_dir / "dossier-eval-results.json"
    personas_output = dated_dir / "personas-team-eval-results.json"
    dossier_code, dossier_verdict, _dossier_out = _run_eval(
        DOSSIER_EVAL,
        ["--aapl-fixture", dated_dir / FILENAME["aapl"].format(
            as_of=as_of),
         "--asml-fixture", dated_dir / FILENAME["asml"].format(
            as_of=as_of),
         "--date", run_date,
         "--output", dossier_output])
    personas_code, personas_verdict, _personas_out = _run_eval(
        PERSONAS_EVAL,
        ["--aapl-fixture", dated_dir / FILENAME["aapl"].format(
            as_of=as_of),
         "--asml-fixture", dated_dir / FILENAME["asml"].format(
            as_of=as_of),
         "--market-fixture",
         dated_dir / FILENAME["market"].format(as_of=as_of),
         "--headlines-fixture",
         dated_dir / FILENAME["headlines_aapl"].format(as_of=as_of),
         "--headlines-asml-fixture",
         dated_dir / FILENAME["headlines_asml"].format(as_of=as_of),
         "--date", run_date,
         "--output", personas_output])
    dossier_class, dossier_detail = _classify_eval(
        dossier_code, dossier_verdict, dossier_output)
    personas_class, personas_detail = _classify_eval(
        personas_code, personas_verdict, personas_output)
    dossier_eval = {"exit_code": dossier_code,
                    "verdict": dossier_verdict,
                    "classification": dossier_class}
    personas_eval = {"exit_code": personas_code,
                     "verdict": personas_verdict,
                     "classification": personas_class}
    if dossier_class == "verdict" and personas_class == "verdict":
        action, reason = "recorded", (
            "fresh recording for "
            f"{as_of}: dossier eval {dossier_verdict.upper()}, "
            f"personas team eval {personas_verdict.upper()} "
            "(both verdicts recorded; a no-edge verdict is a "
            "measurement result, not a refresh failure)")
    else:
        failed = []
        for name, classification, detail, output_path in (
                ("dossier eval", dossier_class, dossier_detail,
                 dossier_output),
                ("personas team eval", personas_class,
                 personas_detail, personas_output)):
            if classification != "fault":
                continue
            note = f"{name} fault: {detail}"
            if output_path.exists():
                output_path.unlink()
                note += (f"; removed {output_path.name} so no "
                         "stale or partial result is published "
                         "as fresh")
            failed.append(note)
        action, reason = "failed", "; ".join(failed)
    summary = {"as_of": as_of, "run_date": run_date,
               "action": action, "reason": reason,
               "fingerprints": fresh_prints,
               "dossier_eval": dossier_eval,
               "personas_eval": personas_eval}
    _write_summary(dated_dir, summary)
    return summary


def _seed_from_branch(out_dir, branch, repo_root):
    """Seed the local out dir from the data branch (genesis if absent)."""
    out_dir = Path(out_dir)
    existing = subprocess.run(
        ["git", "ls-remote", "--exit-code", "--heads", "origin", branch],
        cwd=repo_root, capture_output=True, check=False)
    if existing.returncode != 0:
        return False
    subprocess.run(["git", "fetch", "origin", branch], cwd=repo_root,
                   check=True, capture_output=True)
    archive = subprocess.run(
        ["git", "archive", f"origin/{branch}"], cwd=repo_root,
        capture_output=True, check=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["tar", "-x", "-C", str(out_dir)], input=archive.stdout,
                   check=True, capture_output=True)
    return True


def _normalised_bytes(path):
    """File bytes with CRLF normalised to LF.

    Recordings are written in text mode, so on Windows they
    carry CRLF; git normalises to LF on commit (and the repo
    pins *.json to LF in .gitattributes), so the worktree
    checkout is LF. The invariant is about content, not line
    endings — compare normalised bytes so a Windows checkout
    does not look like a tampered recording. A real content
    change still differs after normalisation and is refused.
    """
    return Path(path).read_bytes().replace(b"\r\n", b"\n")


def _check_publish_invariant(out_dir, as_of, worktree):
    """Fail loudly unless the push touches only the current as_of dir.

    Older recordings are immutable: a publish that rewrites them
    is refused before anything is committed. A clean re-record
    inside the current as_of directory is allowed; anything
    outside it is not.
    """
    out_dir = Path(out_dir)
    for path in sorted(out_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(out_dir)
        remote = worktree / rel
        if not remote.exists():
            continue
        if _normalised_bytes(remote) == _normalised_bytes(path):
            continue  # identical: no change, nothing to refuse
        if rel.parts[0] != as_of:
            raise RuntimeError(
                f"publish refused: {rel} on the data branch would "
                "change, but only the current as_of directory "
                f"({as_of}) may change — older recordings are "
                "immutable.")
    # Every file on the remote must still exist locally (no deletes).
    for path in sorted(worktree.rglob("*")):
        if not path.is_file() or ".git" in path.parts:
            continue
        rel = path.relative_to(worktree)
        if not (out_dir / rel).exists():
            raise RuntimeError(
                f"publish refused: {rel} exists on the data branch "
                "but not locally — the refresh never deletes "
                "recordings.")


def publish(out_dir, as_of, branch, repo_root=None):
    """Commit the out dir to ``branch`` via a git worktree.

    Refuses ``main`` outright. Creates the branch on first use —
    as an ORPHAN, so a data branch holds data only (the
    volatility ledger's branch was created from main's tip and
    carries a full copy of main's code tree; this one does not).
    Commits only when the worktree differs; pushes to origin.
    Returns the commit message, or None when nothing changed.
    """
    out_dir = Path(out_dir)
    if branch == "main":
        raise ValueError("refusing to publish dossier-refresh "
                         "results to main — results live on a data "
                         "branch only")
    root = Path(repo_root) if repo_root else Path.cwd()
    worktree = Path(tempfile.mkdtemp(prefix="dossier-refresh-"))
    try:
        existing = subprocess.run(
            ["git", "ls-remote", "--exit-code", "--heads", "origin",
             branch], cwd=root, capture_output=True, check=False)
        if existing.returncode == 0:
            subprocess.run(["git", "fetch", "origin", branch], cwd=root,
                           check=True, capture_output=True)
            subprocess.run(["git", "-c", "core.autocrlf=false",
                            "worktree", "add", str(worktree),
                            branch], cwd=root, check=True,
                           capture_output=True)
        else:
            subprocess.run(["git", "-c", "core.autocrlf=false",
                            "worktree", "add", "--orphan", "-b", branch,
                            str(worktree)], cwd=root, check=True,
                           capture_output=True)
        _check_publish_invariant(out_dir, as_of, worktree)
        # Copy the whole out dir (seeded from the branch, so the
        # diff is exactly this run's changes).
        subprocess.run(["cp", "-r", f"{out_dir}/.", str(worktree)],
                       check=True)
        subprocess.run(["git", "config", "user.name",
                        "dossier-refresh"],
                       cwd=worktree, check=True)
        subprocess.run(["git", "config", "user.email",
                        "dossier-refresh@users.noreply.github.com"],
                       cwd=worktree, check=True)
        subprocess.run(["git", "add", "-A"], cwd=worktree, check=True)
        diff = subprocess.run(["git", "diff", "--cached", "--quiet"],
                              cwd=worktree, check=False)
        if diff.returncode == 0:
            return None
        message = (f"Weekly dossier refresh: {as_of} "
                   "(data branch only, never main)")
        subprocess.run(["git", "commit", "-m", message], cwd=worktree,
                       check=True, capture_output=True)
        subprocess.run(["git", "push", "origin", branch], cwd=worktree,
                       check=True, capture_output=True)
        return message
    finally:
        subprocess.run(["git", "worktree", "remove", "--force",
                        str(worktree)], cwd=root, check=False,
                       capture_output=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(DEFAULT_OUT),
                        help="local recordings root")
    parser.add_argument("--as-of", default=None,
                        help="as-of date YYYY-MM-DD (default: last "
                        "complete bar)")
    parser.add_argument("--publish-branch", default=DATA_BRANCH)
    parser.add_argument("--publish", action="store_true",
                        help="publish the recordings to the data branch")
    args = parser.parse_args(argv)
    # Seed the local out dir from the data branch first (the
    # volatility-ledger lesson): the runner can only compare
    # against — and publish on top of — what it can see. Genesis
    # when the branch does not exist yet.
    if args.publish:
        _seed_from_branch(args.out, args.publish_branch, Path.cwd())
    try:
        summary = run_refresh(args.out, as_of=args.as_of)
    except RefusedRunError as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(summary, indent=2, sort_keys=True))
    # §31.1: exit 0 when the refresh recorded verdicts (win
    # or no edge) or no-oped; exit 1 only on a fault or fetch
    # failure. Publishing happens either way, so a fault
    # reaches the data branch with its reason.
    exit_code = 0
    if summary["action"] == "failed":
        exit_code = 1
    if args.publish and summary.get("as_of"):
        message = publish(args.out, summary["as_of"],
                          args.publish_branch)
        print(f"published: {message}" if message
              else "published: nothing changed")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
