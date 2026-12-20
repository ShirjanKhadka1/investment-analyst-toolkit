"""Weekly dossier refresh (Round 11, PR 11.3): runner + publish.

The runner re-fetches the real AAPL + ASML dossiers, the
market-context recording and both headline recordings, re-runs
the dossier eval and the personas team eval against the fresh
recordings, and (optionally) publishes the dated directory to
the data branch (data/dossier-refresh) — never to main. A run
with no new filing and no new close is a clean NO-OP: nothing
is written, nothing is committed. These tests run the first
run, the SECOND-RUN no-op, a multi-run and a published failure,
plus publishing against a local bare origin — never the real
data branch. No network: every recording is the committed
2026-11-27 fixture, returned by fake fetchers.
"""
import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = REPO_ROOT / "examples"
AS_OF = "2026-11-27"
AS_OF_NEXT = "2026-12-04"


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_refresh = _load_module(
    "dossier_refresh", REPO_ROOT / "scripts" / "dossier_refresh.py")

_FIXTURES = {
    "aapl": EXAMPLES / "real-aapl-2026-11-27.json",
    "asml": EXAMPLES / "real-asml-2026-11-27.json",
    "market": EXAMPLES / "personas-team-inputs-2026-11-27.json",
    "headlines_aapl": EXAMPLES / "headlines-aapl-2026-11-27.json",
    "headlines_asml": EXAMPLES / "headlines-asml-2026-11-27.json",
}


def _fake_fetchers(as_of=AS_OF, break_aapl=False,
                   no_edge_personas=False):
    """Fake fetchers returning the committed recordings.

    Each writes its (possibly relabelled) recording into the
    dated dir it is given and returns the dict — the same
    contract the real fetchers have. ``break_aapl`` empties the
    AAPL companyfacts, so the dossier eval fails on the AAPL
    half (the failure path, published with its exact reason).
    ``no_edge_personas`` empties the AAPL headlines, so the
    personas eval completes with a genuine NO EDGE verdict
    (headline half: no in-window headline) and a parseable
    output — the shape runs 49261428585 and 49333640122
    produced on 2026-12-14 (dossier WIN, personas NO EDGE).
    Emptying companyfacts instead crashes the dossier eval
    (ValueError, no output), which §31.1 classifies as a
    fault, not a verdict.
    """
    def _make(name):
        def fetch(requested_as_of, dated_dir):
            recording = json.loads(
                _FIXTURES[name].read_text(encoding="utf-8"))
            recording = copy.deepcopy(recording)
            recording["as_of"] = requested_as_of
            if name == "aapl" and break_aapl:
                recording["edgar_facts"] = {}
            if name == "headlines_aapl" and no_edge_personas:
                recording["headlines"] = []
            out = dated_dir / _refresh.FILENAME[name].format(
                as_of=requested_as_of)
            out.write_text(json.dumps(recording, indent=2,
                                      sort_keys=True) + "\n",
                           encoding="utf-8")
            return recording
        return fetch
    return {name: _make(name) for name in _FIXTURES}


def _snapshot(directory):
    """{relative path: bytes} for every file under a directory."""
    directory = Path(directory)
    return {str(p.relative_to(directory)): p.read_bytes()
            for p in sorted(directory.rglob("*")) if p.is_file()}


def _run(out_dir, as_of=AS_OF, **kwargs):
    return _refresh.run_refresh(
        out_dir, as_of=as_of,
        fetchers=_fake_fetchers(as_of=as_of, **kwargs))


def test_first_run_records_and_wins(tmp_path):
    """First run: fresh recording, both evals WIN, summary recorded."""
    out = tmp_path / "refresh"
    summary = _run(out)
    assert summary["action"] == "recorded"
    assert summary["dossier_eval"] == {"exit_code": 0,
                                        "verdict": "win",
                                        "classification": "verdict"}
    assert summary["personas_eval"] == {"exit_code": 0,
                                         "verdict": "win",
                                         "classification": "verdict"}
    dated = out / AS_OF
    for name in ("aapl", "asml", "market", "headlines_aapl",
                 "headlines_asml"):
        assert (dated / _refresh.FILENAME[name].format(
            as_of=AS_OF)).exists()
    assert (dated / "dossier-eval-results.json").exists()
    assert (dated / "personas-team-eval-results.json").exists()
    assert (dated / "refresh-summary.json").exists()
    # The fingerprint carries real filings (not an empty set).
    assert summary["fingerprints"]["AAPL"]["accessions"]
    assert summary["fingerprints"]["ASML"]["accessions"]
    assert summary["fingerprints"]["AAPL"]["last_close"] == AS_OF


def test_second_run_is_clean_noop(tmp_path):
    """Second run, same inputs: no-op, dated dir byte-identical."""
    out = tmp_path / "refresh"
    first = _run(out)
    assert first["action"] == "recorded"
    before = _snapshot(out)
    second = _run(out)
    assert second["action"] == "no-op"
    assert "no new filing" in second["reason"]
    # The previous eval verdicts ride along on the no-op summary.
    assert second["dossier_eval"] == first["dossier_eval"]
    assert second["personas_eval"] == first["personas_eval"]
    assert _snapshot(out) == before


def test_multi_run_writes_second_dated_dir(tmp_path):
    """A later as_of writes a second dated dir and leaves the
    first one byte-identical (older recordings are immutable)."""
    out = tmp_path / "refresh"
    assert _run(out)["action"] == "recorded"
    first_dir = _snapshot(out / AS_OF)
    second = _run(out, as_of=AS_OF_NEXT)
    assert second["action"] == "recorded"
    assert second["dossier_eval"]["verdict"] == "win"
    assert second["personas_eval"]["verdict"] == "win"
    assert (out / AS_OF_NEXT / "refresh-summary.json").exists()
    assert _snapshot(out / AS_OF) == first_dir


def test_no_edge_verdict_is_recorded_and_passes(tmp_path):
    """Round 31 (§31.1): a NO EDGE verdict is a measurement
    result, not a refresh failure. The emptied AAPL headlines
    make the personas eval return a genuine NO EDGE verdict
    (exit 1 standalone, parseable output) while the dossier
    eval wins: the refresh records both verdicts, publishes
    them, and main() exits 0. Before §31.1 this exact shape
    failed runs 49261428585 and 49333640122 after they had
    already published."""
    out = tmp_path / "refresh"
    summary = _run(out, no_edge_personas=True)
    assert summary["personas_eval"]["verdict"] == "no edge"
    assert summary["personas_eval"]["exit_code"] == 1
    assert summary["personas_eval"]["classification"] == "verdict"
    assert summary["dossier_eval"]["verdict"] == "win"
    assert summary["dossier_eval"]["classification"] == "verdict"
    assert summary["action"] == "recorded"
    assert "NO EDGE" in summary["reason"]
    dated = out / AS_OF
    assert (dated / "personas-team-eval-results.json").exists()
    assert (dated / "dossier-eval-results.json").exists()
    assert (dated / "refresh-summary.json").exists()
    # main() exits 0: the refresh succeeded and recorded the
    # verdict (fetchers swapped in-process; the CLI entry
    # point itself is exercised, not the network).
    original_fetchers = _refresh._default_fetchers
    _refresh._default_fetchers = lambda: _fake_fetchers(
        as_of=AS_OF, no_edge_personas=True)
    try:
        assert _refresh.main(["--out", str(out), "--as-of", AS_OF]) == 0
    finally:
        _refresh._default_fetchers = original_fetchers


def test_eval_fault_is_published_with_reason(tmp_path):
    """Round 31 (§31.1): a genuine eval fault still fails
    loudly. A simulated personas-eval crash (exit 2, no
    verdict line, a partial output file written) makes the
    run a failure: the summary names the fault, the partial
    file is removed so no stale result is published as
    fresh, and main() maps the failed action to exit 1."""
    out = tmp_path / "refresh"
    original_run_eval = _refresh._run_eval

    def crashing_run_eval(script, args):
        if script == _refresh.PERSONAS_EVAL:
            output = Path(args[args.index("--output") + 1])
            output.write_text('{"partial": ', encoding="utf-8")
            return 2, "unknown", "Traceback (most recent call last):"
        return original_run_eval(script, args)

    _refresh._run_eval = crashing_run_eval
    try:
        summary = _run(out)
    finally:
        _refresh._run_eval = original_run_eval
    assert summary["action"] == "failed"
    assert "personas team eval fault" in summary["reason"]
    assert summary["personas_eval"]["classification"] == "fault"
    assert summary["dossier_eval"]["classification"] == "verdict"
    dated = out / AS_OF
    assert not (dated / "personas-team-eval-results.json").exists()
    assert (dated / "dossier-eval-results.json").exists()
    assert (dated / "refresh-summary.json").exists()
    # main() maps the failed action to exit 1.
    original_fetchers = _refresh._default_fetchers
    _refresh._default_fetchers = lambda: _fake_fetchers(as_of=AS_OF)
    _refresh._run_eval = crashing_run_eval
    try:
        assert _refresh.main(["--out", str(out), "--as-of", AS_OF]) == 1
    finally:
        _refresh._default_fetchers = original_fetchers
        _refresh._run_eval = original_run_eval


def test_cli_help_runs(tmp_path):
    """The workflow's entry point runs: --help exits 0."""
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "dossier_refresh.py"),
         "--help"], capture_output=True, text=True, check=False)
    assert proc.returncode == 0
    assert "--publish" in proc.stdout


# --- publish: against a local bare origin -----------------------------------

def _make_git_repo(tmp_path):
    """A temp repo with a local bare origin, ready for publish()."""
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "--bare", str(origin)], check=True,
                   capture_output=True)
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-b", "main", str(repo)], check=True,
                   capture_output=True)
    for key, value in (("user.name", "test"),
                       ("user.email", "test@example.invalid")):
        subprocess.run(["git", "-C", str(repo), "config", key, value],
                       check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "remote", "add", "origin",
                    str(origin)], check=True, capture_output=True)
    (repo / "README.md").write_text("test\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "README.md"],
                   check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"],
                   check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "push", "origin", "main"],
                   check=True, capture_output=True)
    return repo, origin


def _origin_tree(origin, branch):
    proc = subprocess.run(
        ["git", "--git-dir", str(origin), "ls-tree", "-r", "--name-only",
         branch], capture_output=True, text=True, check=True)
    return proc.stdout.splitlines()


def test_publish_genesis_orphan_second_publish_noop_and_tamper_refused(
        tmp_path):
    """Publish 1 (genesis): the data branch holds DATA ONLY — no
    main code (orphan genesis, unlike the ledger branch). Publish
    2 (nothing changed): None. Then a tampered older recording is
    refused, and publishing to main is refused outright."""
    repo, origin = _make_git_repo(tmp_path)
    out = tmp_path / "refresh"
    assert _run(out)["action"] == "recorded"
    message = _refresh.publish(
        out, AS_OF, "data/dossier-refresh", repo_root=repo)
    assert message is not None and AS_OF in message
    tree = _origin_tree(origin, "data/dossier-refresh")
    # Data only: every path is under the dated directory.
    assert tree, "data branch is empty after publish"
    assert all(p.startswith(f"{AS_OF}/") for p in tree), tree
    assert f"{AS_OF}/refresh-summary.json" in tree
    assert "README.md" not in tree
    # Second publish, nothing changed: no new commit.
    assert _refresh.publish(
        out, AS_OF, "data/dossier-refresh", repo_root=repo) is None
    # A tampered older recording is refused: run a later as_of,
    # publish it, then tamper the first dir and try to publish
    # the second as_of again.
    assert _run(out, as_of=AS_OF_NEXT)["action"] == "recorded"
    assert _refresh.publish(
        out, AS_OF_NEXT, "data/dossier-refresh",
        repo_root=repo) is not None
    tampered = out / AS_OF / "refresh-summary.json"
    tampered.write_text("tampered\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="publish refused"):
        _refresh.publish(out, AS_OF_NEXT, "data/dossier-refresh",
                         repo_root=repo)
    # Publishing to main is refused outright.
    with pytest.raises(ValueError, match="refusing to publish"):
        _refresh.publish(out, AS_OF, "main", repo_root=repo)


def _to_crlf(directory):
    """Rewrite every file under a directory with CRLF line
    endings (what text-mode writes produce on Windows)."""
    for p in sorted(Path(directory).rglob("*")):
        if p.is_file():
            data = p.read_bytes().replace(b"\r\n", b"\n")
            p.write_bytes(data.replace(b"\n", b"\r\n"))


def test_publish_invariant_crlf_vs_lf_is_not_tampering(tmp_path):
    """The invariant compares content, not line endings.

    Regression for PR #73 (Windows-only CI failure): on
    Windows the local recordings are CRLF (text-mode writes)
    while the worktree checkout is LF (git normalises on
    commit), so a raw byte comparison refused every publish
    of a later as_of as tampering. CRLF vs LF must not
    refuse; a real content change in an older dir still
    must.
    """
    out = tmp_path / "out"
    worktree = tmp_path / "worktree"
    content = b'{\n  "a": 1\n}\n'
    (out / AS_OF).mkdir(parents=True)
    (out / AS_OF / "dossier-eval-results.json").write_bytes(
        content.replace(b"\n", b"\r\n"))
    (worktree / AS_OF).mkdir(parents=True)
    (worktree / AS_OF / "dossier-eval-results.json").write_bytes(content)
    # Identical content, CRLF vs LF: no refusal.
    _refresh._check_publish_invariant(out, AS_OF_NEXT, worktree)
    # A real content change in the older dir: refused.
    (out / AS_OF / "dossier-eval-results.json").write_bytes(
        b'{\n  "a": 2\n}\n')
    with pytest.raises(RuntimeError, match="publish refused"):
        _refresh._check_publish_invariant(out, AS_OF_NEXT, worktree)


def test_publish_crlf_recordings_windows_line_endings(
        tmp_path, monkeypatch):
    """Full publish flow under Windows conditions: CRLF
    recordings + core.autocrlf=true (the Windows git
    default, injected via GIT_CONFIG_* so it holds on every
    platform). Genesis, no-op second publish, and the later
    as_of publish must all succeed; a tampered older
    recording is still refused. Without the CRLF
    normalisation in _check_publish_invariant, the later
    as_of publish raised "publish refused" for the older
    dir (PR #73, Windows-only CI failure)."""
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "core.autocrlf")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "true")
    repo, _origin = _make_git_repo(tmp_path)
    out = tmp_path / "refresh"
    assert _run(out)["action"] == "recorded"
    _to_crlf(out)
    assert _refresh.publish(
        out, AS_OF, "data/dossier-refresh",
        repo_root=repo) is not None
    assert _refresh.publish(
        out, AS_OF, "data/dossier-refresh", repo_root=repo) is None
    assert _run(out, as_of=AS_OF_NEXT)["action"] == "recorded"
    _to_crlf(out / AS_OF_NEXT)
    assert _refresh.publish(
        out, AS_OF_NEXT, "data/dossier-refresh",
        repo_root=repo) is not None
    tampered = out / AS_OF / "refresh-summary.json"
    tampered.write_text("tampered\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="publish refused"):
        _refresh.publish(out, AS_OF_NEXT, "data/dossier-refresh",
                         repo_root=repo)
