"""Persisted run summaries tests (Round 28, PR 28.2; protocol
§28.2).

Synthetic only — no network, no live prices, no live call
logged. ``run_day`` is driven with an injected fake fetch (the
pattern of ``tests/test_track_record_append_only.py``) and
``publish()`` against a throwaway bare origin. Pins:

- the summary dict is appended to ``run-summaries.jsonl``
  exactly once per completed run, with exact content;
- a refused run appends nothing;
- the publish append-only invariant refuses a summaries file
  that drops remote rows, and a missing local summaries file
  when the remote already holds rows;
- a genesis publish creates the summaries file on the branch;
- ``scripts/forward_clock_rollup.py`` counts reasons, outcomes,
  run dates and knn15_5d model calls on synthetic multi-run
  files (a zero-knn history and a with-model-calls history),
  reports zero runs plainly on a missing/empty file, and never
  writes anywhere.
"""
import importlib.util
import json
import subprocess
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_daily = _load_module("track_record_daily",
                      REPO_ROOT / "scripts" / "track_record_daily.py")
_rollup = _load_module(
    "forward_clock_rollup",
    REPO_ROOT / "scripts" / "forward_clock_rollup.py")
run_day = _daily.run_day
RefusedRunError = _daily.RefusedRunError


# --- fixtures ------------------------------------------------------------

def _dates_through(end):
    out = []
    day = date(2026, 8, 10)
    end = date.fromisoformat(str(end))
    while day <= end:
        if day.weekday() < 5:
            out.append(day)
        day += timedelta(days=1)
    return out


def _pairs(dates, start_close=100.0, step=0.5):
    return [(d.isoformat(), start_close + i * step)
            for i, d in enumerate(dates)]


def _series(end):
    out = {}
    for symbol in ("SPY", "AAPL", "VT", "NIFTYBEES.NS", "ISF.L",
                   "EURUSD=X", "BTC-USD"):
        out[symbol] = _pairs(_dates_through(end))
    for symbol, base, step in (("^GSPC", 5000.0, 5.0),
                               ("^NSEI", 25000.0, 25.0),
                               ("^FTSE", 9000.0, 9.0)):
        out[symbol] = _pairs(_dates_through(end), base, step)
    return out


PROFILE_OF = {"SPY": "us", "AAPL": "us", "VT": "us",
              "NIFTYBEES.NS": "india", "ISF.L": "uk",
              "EURUSD=X": "fx", "BTC-USD": "crypto",
              "^GSPC": "us", "^NSEI": "india", "^FTSE": "uk"}
SESSION_START_UTC = {"us": (14, 30), "india": (3, 45), "uk": (8, 0),
                     "crypto": (0, 0), "fx": (0, 0)}


def _fake_fetch(series, now):
    """``fetch(symbol, kind)`` serving only bars whose session has
    started by ``now`` — like Yahoo, not like a static file."""
    def fetch(symbol, kind="stock"):
        if symbol not in series:
            raise RuntimeError(f"no fixture series for {symbol}")
        hour, minute = SESSION_START_UTC[PROFILE_OF[symbol]]
        start = now.replace(hour=hour, minute=minute, second=0,
                            microsecond=0)
        pairs = [(d, c) for d, c in series[symbol]
                 if date.fromisoformat(d) < now.date()
                 or (date.fromisoformat(d) == now.date()
                     and now >= start)]
        return {"pairs": pairs, "source": "yahoo", "symbol": symbol}
    return fetch


def _at(hour, minute=0, day="2026-11-13"):
    return datetime.fromisoformat(
        f"{day}T{hour:02d}:{minute:02d}:00+00:00")


def _paths(tmp_path):
    return {
        "calls": tmp_path / "calls-v2.jsonl",
        "out": tmp_path / "track-record.md",
        "missed": tmp_path / "missed_days.jsonl",
        "bars": tmp_path / "bars",
        "summaries": tmp_path / "run-summaries.jsonl",
    }


def _run(paths, as_of, series, now, **kwargs):
    return run_day(paths["calls"], paths["out"], paths["bars"],
                   paths["missed"], as_of,
                   fetch=_fake_fetch(series, now), now=now,
                   summaries_path=paths["summaries"], **kwargs)


def _make_git_repo(tmp_path):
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


def _origin_file(origin, branch, name):
    proc = subprocess.run(
        ["git", "--git-dir", str(origin), "show", f"{branch}:{name}"],
        capture_output=True, text=True, check=True)
    return proc.stdout


def _publish(paths, repo):
    return _daily.publish(
        [paths["calls"], paths["out"], paths["missed"],
         paths["summaries"]], "data/track-record", repo_root=repo)


def _summary_row(as_of, diagnostics):
    """A synthetic persisted summary row (rollup fixtures)."""
    return {"as_of": as_of, "calls_logged": 0, "calls_settled": 0,
            "missed_days": 0, "provisional_logged": 0,
            "head_hash": None, "run_started_utc": f"{as_of}T22:00:00+00:00",
            "last_bar_date": {},
            "forward_clock_diagnostics": diagnostics,
            "n_settled": 0}


def _diag(reason, outcome, abstention=None, fallback=None):
    return {"reason": reason, "outcome": outcome,
            "model_abstention_reason": abstention,
            "fallback_rule_id": fallback, "detail": {}}


def _write_summaries(path, rows):
    path.write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows),
        encoding="utf-8")


# --- run_day persistence -------------------------------------------------

def test_summary_appended_once_with_exact_content(tmp_path):
    paths = _paths(tmp_path)
    series = _series("2026-11-20")
    summary = _run(paths, "2026-11-06", series,
                   _at(22, day="2026-11-06"))
    raw = paths["summaries"].read_bytes()
    assert b"\r" not in raw  # LF on every OS, like the other logs
    lines = raw.decode("utf-8").splitlines()
    assert len(lines) == 1
    # Exact content: the persisted line is the returned summary
    # dict, byte-for-byte the sorted-key JSON of it.
    assert lines[0] == json.dumps(summary, sort_keys=True)
    assert json.loads(lines[0]) == summary
    assert summary["as_of"] == "2026-11-06"
    assert set(summary["forward_clock_diagnostics"]) == {
        "SPY", "AAPL", "VT", "NIFTYBEES.NS", "ISF.L",
        "EURUSD=X", "BTC-USD"}


def test_two_completed_runs_append_two_lines_in_order(tmp_path):
    paths = _paths(tmp_path)
    series = _series("2026-11-20")
    first = _run(paths, "2026-11-06", series,
                 _at(22, day="2026-11-06"))
    second = _run(paths, "2026-11-09", series,
                  _at(22, day="2026-11-09"))
    lines = paths["summaries"].read_text(
        encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0]) == first
    assert json.loads(lines[1]) == second
    # Append-only: run 1's line is a byte prefix after run 2.
    assert paths["summaries"].read_bytes().startswith(
        (lines[0] + "\n").encode("utf-8"))


def test_refused_run_appends_nothing(tmp_path):
    paths = _paths(tmp_path)
    series = _series("2026-11-20")
    # 12:25 UTC: ISF.L's session is open with a partial bar —
    # the run refuses before anything is logged or persisted.
    with pytest.raises(RefusedRunError):
        _run(paths, "2026-11-13", series, _at(12, 25))
    assert not paths["summaries"].exists()
    assert not paths["calls"].exists()

    # A refused run after a completed one leaves the existing
    # summaries byte-identical.
    _run(paths, "2026-11-06", series, _at(22, day="2026-11-06"))
    before = paths["summaries"].read_bytes()
    with pytest.raises(RefusedRunError):
        _run(paths, "2026-11-13", series, _at(12, 25))
    assert paths["summaries"].read_bytes() == before


def test_summaries_path_defaults_beside_calls(tmp_path):
    paths = _paths(tmp_path)
    series = _series("2026-11-20")
    run_day(paths["calls"], paths["out"], paths["bars"],
            paths["missed"], "2026-11-06",
            fetch=_fake_fetch(series, _at(22, day="2026-11-06")),
            now=_at(22, day="2026-11-06"))
    default = tmp_path / "run-summaries.jsonl"
    assert len(default.read_text(
        encoding="utf-8").splitlines()) == 1


# --- publish invariant + genesis -----------------------------------------

def test_publish_invariant_refuses_summaries_dropping_remote_rows(
        tmp_path):
    remote_dir = tmp_path / "remote"
    remote_dir.mkdir()
    row = _summary_row("2026-11-06", {})
    _write_summaries(remote_dir / "run-summaries.jsonl", [row])
    # Local file with the remote row dropped (empty file).
    local = tmp_path / "run-summaries.jsonl"
    local.write_text("", encoding="utf-8")
    with pytest.raises(RuntimeError, match="run-summaries"):
        _daily._check_publish_invariant([local], remote_dir)
    # Local file with a different row substituted.
    _write_summaries(local, [_summary_row("2026-11-07", {})])
    with pytest.raises(RuntimeError, match="run-summaries"):
        _daily._check_publish_invariant([local], remote_dir)
    # A strict extension is accepted.
    _write_summaries(local, [row, _summary_row("2026-11-09", {})])
    _daily._check_publish_invariant([local], remote_dir)


def test_publish_refuses_missing_local_summaries_when_remote_has_rows(
        tmp_path):
    paths = _paths(tmp_path)
    series = _series("2026-11-20")
    repo, origin = _make_git_repo(tmp_path)
    _run(paths, "2026-11-06", series, _at(22, day="2026-11-06"))
    assert _publish(paths, repo) is not None
    # The unseeded second run: local summaries file missing
    # while the branch holds a summary row. Publish must refuse
    # loudly, not publish an empty file over the remote rows.
    paths["summaries"].unlink()
    with pytest.raises(RuntimeError, match="run-summaries"):
        _publish(paths, repo)
    remote = _origin_file(origin, "data/track-record",
                          "run-summaries.jsonl")
    assert len(remote.splitlines()) == 1


def test_genesis_publish_creates_summaries_file(tmp_path):
    paths = _paths(tmp_path)
    series = _series("2026-11-20")
    repo, origin = _make_git_repo(tmp_path)
    _run(paths, "2026-11-06", series, _at(22, day="2026-11-06"))
    assert _publish(paths, repo) is not None
    remote = _origin_file(origin, "data/track-record",
                          "run-summaries.jsonl")
    assert remote == paths["summaries"].read_text(encoding="utf-8")
    assert len(remote.splitlines()) == 1
    assert json.loads(remote)["as_of"] == "2026-11-06"


def test_genesis_publish_with_missing_local_summaries_creates_empty(
        tmp_path):
    # Remote has no summaries file/rows: a missing local file
    # publishes as empty (genesis), exactly like missed_days.
    paths = _paths(tmp_path)
    series = _series("2026-11-20")
    repo, origin = _make_git_repo(tmp_path)
    _run(paths, "2026-11-06", series, _at(22, day="2026-11-06"))
    paths["summaries"].unlink()
    assert _publish(paths, repo) is not None
    assert _origin_file(origin, "data/track-record",
                        "run-summaries.jsonl") == ""


# --- rollup ---------------------------------------------------------------

def test_rollup_zero_knn_history(tmp_path):
    path = tmp_path / "run-summaries.jsonl"
    _write_summaries(path, [
        _summary_row("2026-12-08", {
            "SPY": _diag("missing_volumes", "price_rule_fallback",
                         abstention="missing_volumes",
                         fallback="sma50_trend"),
            "EURUSD=X": _diag("zero_entry_bar_volume",
                              "price_rule_fallback",
                              abstention="zero_entry_bar_volume",
                              fallback="mom20_sign"),
        }),
        _summary_row("2026-12-09", {
            "SPY": _diag("open_counting_call_blocking", "no_call"),
            "EURUSD=X": _diag("zero_entry_bar_volume",
                              "price_rule_fallback",
                              abstention="zero_entry_bar_volume",
                              fallback="mom20_sign"),
        }),
        _summary_row("2026-12-10", {
            "SPY": _diag("open_counting_call_blocking", "no_call"),
            "EURUSD=X": _diag("fetch_failure", "no_call"),
        }),
    ])
    census = _rollup.rollup(_rollup.load_summaries(path))
    assert census["runs_observed"] == 3
    assert census["first_run_date"] == "2026-12-08"
    assert census["last_run_date"] == "2026-12-10"
    spy = census["symbols"]["SPY"]
    assert spy["runs_observed"] == 3
    assert spy["reasons"] == {"missing_volumes": 1,
                              "open_counting_call_blocking": 2}
    assert spy["outcomes"] == {"no_call": 2,
                               "price_rule_fallback": 1}
    assert spy["first_run_date"] == "2026-12-08"
    assert spy["last_run_date"] == "2026-12-10"
    assert spy["knn15_5d_model_calls"] == 0
    fx = census["symbols"]["EURUSD=X"]
    assert fx["reasons"] == {"fetch_failure": 1,
                             "zero_entry_bar_volume": 2}
    assert fx["knn15_5d_model_calls"] == 0


def test_rollup_with_model_calls(tmp_path):
    path = tmp_path / "run-summaries.jsonl"
    _write_summaries(path, [
        _summary_row("2026-12-11", {
            "SPY": _diag("model_call_made", "model_call_made"),
            "AAPL": _diag("model_call_made", "model_call_made"),
            "VT": _diag("fewer_than_1008_bars",
                        "price_rule_fallback",
                        abstention="fewer_than_1008_bars",
                        fallback="sma50_trend"),
        }),
        _summary_row("2026-12-14", {
            "SPY": _diag("open_counting_call_blocking", "no_call"),
            "AAPL": _diag("open_counting_call_blocking", "no_call"),
            "VT": _diag("model_call_made", "model_call_made"),
        }),
    ])
    census = _rollup.rollup(_rollup.load_summaries(path))
    assert census["runs_observed"] == 2
    assert census["symbols"]["SPY"]["knn15_5d_model_calls"] == 1
    assert census["symbols"]["AAPL"]["knn15_5d_model_calls"] == 1
    vt = census["symbols"]["VT"]
    assert vt["knn15_5d_model_calls"] == 1
    assert vt["reasons"] == {"fewer_than_1008_bars": 1,
                             "model_call_made": 1}
    assert vt["first_run_date"] == "2026-12-11"
    assert vt["last_run_date"] == "2026-12-14"
    table = _rollup.render_table(census)
    assert "runs observed: 2" in table
    assert "SPY" in table and "model_call_made=1" in table


def test_rollup_missing_file_reports_zero_runs(tmp_path, capsys):
    missing = tmp_path / "run-summaries.jsonl"
    census = _rollup.rollup(_rollup.load_summaries(missing))
    assert census == {"runs_observed": 0, "first_run_date": None,
                      "last_run_date": None, "symbols": {}}
    assert _rollup.main([str(missing)]) == 0
    out = capsys.readouterr().out
    assert '"runs_observed": 0' in out
    assert "zero runs observed" in out
    assert not missing.exists()  # read-only: nothing created


def test_rollup_empty_file_reports_zero_runs_and_writes_nothing(
        tmp_path, capsys):
    path = tmp_path / "run-summaries.jsonl"
    path.write_text("", encoding="utf-8")
    before = {p.name for p in tmp_path.iterdir()}
    assert _rollup.main([str(path)]) == 0
    out = capsys.readouterr().out
    assert '"runs_observed": 0' in out
    assert "zero runs observed" in out
    assert path.read_text(encoding="utf-8") == ""
    assert {p.name for p in tmp_path.iterdir()} == before


def test_rollup_malformed_line_fails_loudly(tmp_path):
    path = tmp_path / "run-summaries.jsonl"
    path.write_text('{"as_of": "2026-12-11"}\nnot json\n',
                    encoding="utf-8")
    with pytest.raises(ValueError, match=":2:"):
        _rollup.load_summaries(path)
    assert _rollup.main([str(path)]) == 1
