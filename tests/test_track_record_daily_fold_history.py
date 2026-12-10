"""Runner hook for the fold-history store (Round 22, PR 22.2; protocol §22.2).

``run_day`` with an injected fake fetch (canned pairs + volumes,
no network): settling a knn15_5d call appends exactly one fold
row with the call's raw P(up) and the realised direction; settling
a price-rule call appends nothing; a re-run appends no duplicate.
The publish invariant checks the fold store's chain the same way
it checks the calls log.
"""
import importlib.util
import json
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from toolkit import decision_log
from toolkit.decision_log import load_calls
from toolkit.fold_history import (
    FOLD_HISTORY_FILE,
    load_fold_history,
    verify_fold_chain,
)
from toolkit.knn15_5d_call import RULE_ID

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_daily_script():
    """Load scripts/track_record_daily.py by path (not on sys.path)."""
    spec = importlib.util.spec_from_file_location(
        "track_record_daily",
        REPO_ROOT / "scripts" / "track_record_daily.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_daily = _load_daily_script()
run_day = _daily.run_day

SYMBOLS = ["SPY", "AAPL", "VT", "NIFTYBEES.NS", "ISF.L",
           "EURUSD=X", "BTC-USD"]
INDEX_SYMBOLS = {"^GSPC", "^NSEI", "^FTSE"}


def _synthetic_series(end=date(2026, 12, 31), seed=20261209, daily=False):
    """(date, close) bars, 2022-01-03 through ``end``.

    A seeded random walk (deterministic): ~1300 weekday bars,
    comfortably above the 1008-bar training window. ``daily``
    emits a bar every calendar day (crypto trades weekends — a
    weekday-only BTC series would never settle: its 5-trading-day
    settlement date lands on a Saturday with no bar). Returns
    ``(bars, volumes)`` with a positive volume per bar.
    """
    rng = random.Random(seed)
    dates = []
    day = date(2022, 1, 3)
    while day <= end:
        if daily or day.weekday() < 5:
            dates.append(day)
        day += timedelta(days=1)
    bars = []
    price = 100.0
    for d in dates:
        price *= (1.0 + rng.gauss(0.0, 0.01))
        bars.append((d.isoformat(), price))
    volumes = {d.isoformat(): 1_000_000.0 + i
               for i, d in enumerate(dates)}
    return bars, volumes


def _fake_fetch_factory(volumes_by_symbol, zero_volume_for=()):
    """``fetch(symbol, kind)`` returning canned pairs + volumes.

    Watchlist symbols get their series (+ volumes when listed);
    index symbols (^GSPC/^NSEI/^FTSE, fetched at settlement) get
    the SPY series — settlement only needs closes on the entry
    and settlement dates. ``zero_volume_for`` symbols get an
    all-zero volumes mapping (the EURUSD=X shape).
    """
    series = {}
    for i, symbol in enumerate(SYMBOLS):
        # BTC-USD trades weekends: daily bars, or its settlement
        # date lands on a Saturday with no bar and it never settles.
        series[symbol] = _synthetic_series(
            seed=20261209 + i, daily=(symbol == "BTC-USD"))
    index_bars = series["SPY"][0]

    def fetch(symbol, kind="stock"):
        if symbol in INDEX_SYMBOLS:
            return {"pairs": index_bars, "source": "yahoo"}
        bars, volumes = series[symbol]
        result = {"pairs": bars, "source": "yahoo"}
        if symbol in zero_volume_for:
            result["volumes"] = {d: 0.0 for d in volumes}
        elif symbol in volumes_by_symbol:
            result["volumes"] = volumes_by_symbol[symbol]
        return result

    return fetch


def _all_volumes():
    return {s: _synthetic_series(seed=20261209 + i,
                                 daily=(s == "BTC-USD"))[1]
            for i, s in enumerate(SYMBOLS)}


def _run(tmp_path, as_of, fetch, now, fold_history_path=None):
    calls = tmp_path / "calls.jsonl"
    if not calls.exists():
        calls.write_text("", encoding="utf-8")
    kwargs = {}
    if fold_history_path is not None:
        kwargs["fold_history_path"] = fold_history_path
    summary = run_day(calls, tmp_path / "out.md", tmp_path / "bars",
                      tmp_path / "missed.jsonl", as_of, fetch=fetch,
                      now=now, **kwargs)
    return summary, load_calls(calls)


# --- the hook ---------------------------------------------------------------

def test_run_day_creates_empty_fold_history_when_nothing_settles(tmp_path):
    fold_path = tmp_path / "folds" / FOLD_HISTORY_FILE
    fetch = _fake_fetch_factory(_all_volumes(),
                                zero_volume_for={"EURUSD=X"})
    summary, calls = _run(
        tmp_path, date(2026, 12, 8), fetch,
        datetime(2026, 12, 8, 22, 0, tzinfo=timezone.utc),
        fold_history_path=fold_path)
    assert summary["calls_logged"] == 7
    assert summary["calls_settled"] == 0
    # The store is created (empty) so publish() copies it cleanly.
    assert fold_path.exists()
    assert fold_path.read_text(encoding="utf-8") == ""
    assert load_fold_history(fold_path) == []
    # The knn15 call rows record their training window, so the
    # fold row written at settlement carries the window the call
    # actually trained on.
    knn_calls = [c for c in calls if c["rule_id"] == RULE_ID]
    assert len(knn_calls) == 6
    assert all(c["training_window_bars"] == 1008 for c in knn_calls)


def test_settling_knn15_calls_appends_one_fold_row_each(tmp_path):
    fold_path = tmp_path / "folds" / FOLD_HISTORY_FILE
    fetch = _fake_fetch_factory(_all_volumes(),
                                zero_volume_for={"EURUSD=X"})
    now1 = datetime(2026, 12, 8, 22, 0, tzinfo=timezone.utc)
    _run(tmp_path, date(2026, 12, 8), fetch, now1,
         fold_history_path=fold_path)
    assert load_fold_history(fold_path) == []
    # 2026-12-15 is 5 trading days after the 2026-12-08 entry
    # bar: every 12-08 call settles on this run.
    now2 = datetime(2026, 12, 15, 22, 0, tzinfo=timezone.utc)
    summary, calls = _run(tmp_path, date(2026, 12, 15), fetch, now2,
                          fold_history_path=fold_path)
    assert summary["calls_settled"] == 7
    rows = load_fold_history(fold_path)
    assert verify_fold_chain(fold_path) == []
    # Six knn15_5d calls settled; the EURUSD=X price-rule call
    # settled too but appends no fold row (its 0.5 is a neutral
    # prior, not a measured P(up)).
    assert len(rows) == 6
    assert {r["symbol"] for r in rows} == {
        "SPY", "AAPL", "VT", "NIFTYBEES.NS", "ISF.L", "BTC-USD"}
    settled = {c["symbol"]: c for c in calls
               if c["status"] == "settled"}
    for row in rows:
        call = settled[row["symbol"]]
        assert row["prediction_date"] == call["date"] == "2026-12-08"
        assert row["rule_id"] == RULE_ID
        assert row["rule_version"] == "1.1.0"
        assert row["p_up_raw"] == call["confidence"]
        assert row["horizon_days"] == 5
        assert row["source"] == "forward"
        assert row["training_window_bars"] == 1008
        # Realised direction from the settled call's own prices:
        # up iff the realised close is above the entry close.
        want = ("up" if float(call["realised_close"])
                > float(call["entry_close"]) else "down")
        assert row["realised_direction"] == want
    # No fold row for the price-rule settlement.
    assert all(r["symbol"] != "EURUSD=X" for r in rows)


def test_re_run_after_settlement_appends_no_duplicate_fold_row(tmp_path):
    fold_path = tmp_path / "folds" / FOLD_HISTORY_FILE
    fetch = _fake_fetch_factory(_all_volumes(),
                                zero_volume_for={"EURUSD=X"})
    _run(tmp_path, date(2026, 12, 8), fetch,
         datetime(2026, 12, 8, 22, 0, tzinfo=timezone.utc),
         fold_history_path=fold_path)
    _run(tmp_path, date(2026, 12, 15), fetch,
         datetime(2026, 12, 15, 22, 0, tzinfo=timezone.utc),
         fold_history_path=fold_path)
    first = load_fold_history(fold_path)
    assert len(first) == 6
    # Re-run the same date: nothing settles twice (settle_call
    # refuses settled calls), so no fold row is appended again.
    summary, _calls = _run(
        tmp_path, date(2026, 12, 15), fetch,
        datetime(2026, 12, 15, 22, 0, tzinfo=timezone.utc),
        fold_history_path=fold_path)
    assert summary["calls_settled"] == 0
    assert load_fold_history(fold_path) == first
    assert verify_fold_chain(fold_path) == []


def test_settling_price_rule_calls_appends_no_fold_rows(tmp_path):
    # No volumes anywhere: every slot goes to the price rule, so
    # settling appends no fold rows at all.
    fold_path = tmp_path / "folds" / FOLD_HISTORY_FILE
    fetch = _fake_fetch_factory({})
    _run(tmp_path, date(2026, 12, 8), fetch,
         datetime(2026, 12, 8, 22, 0, tzinfo=timezone.utc),
         fold_history_path=fold_path)
    summary, calls = _run(
        tmp_path, date(2026, 12, 15), fetch,
        datetime(2026, 12, 15, 22, 0, tzinfo=timezone.utc),
        fold_history_path=fold_path)
    assert summary["calls_settled"] == 7
    assert all(c["rule_id"] != RULE_ID for c in calls)
    assert load_fold_history(fold_path) == []


def test_fold_history_defaults_next_to_the_calls_file(tmp_path):
    # No explicit path: the store lands next to the calls file.
    fetch = _fake_fetch_factory(_all_volumes(),
                                zero_volume_for={"EURUSD=X"})
    _run(tmp_path, date(2026, 12, 8), fetch,
         datetime(2026, 12, 8, 22, 0, tzinfo=timezone.utc))
    default_path = tmp_path / FOLD_HISTORY_FILE
    assert default_path.exists()
    assert default_path.read_text(encoding="utf-8") == ""


def test_settle_due_calls_without_fold_path_appends_nothing(tmp_path):
    # Direct callers that pass no fold_history_path keep the old
    # behaviour: the call settles, no fold file appears.
    path = tmp_path / "calls.jsonl"
    missed = tmp_path / "missed_days.jsonl"
    decision_log.write_call(path, {
        "date": "2026-11-20", "symbol": "SPY", "exchange": "NYSE Arca",
        "thesis": "knn15_5d v1.1.0", "horizon_days": 5,
        "expected": "up", "sources": ["yahoo"], "confidence": 0.6,
        "rule_id": RULE_ID, "rule_version": "1.1.0",
        "entry_close": 100.0, "bar_date": "2026-11-19",
        "prev_5d_return": 0.01})
    bars = [{"date": d, "open": 105.0, "high": 105.0, "low": 105.0,
             "close": 105.0}
            for d in ("2026-11-19", "2026-11-20", "2026-11-23",
                      "2026-11-24", "2026-11-25", "2026-11-27")]
    observed = frozenset(b["date"] for b in bars) | {"2026-11-26"}
    index_bars = [
        {"date": "2026-11-19", "open": 6000.0, "high": 6000.0,
         "low": 6000.0, "close": 6000.0},
        {"date": "2026-11-27", "open": 6060.0, "high": 6060.0,
         "low": 6060.0, "close": 6060.0}]
    settled = _daily._settle_due_calls(
        path, decision_log.load_calls(path), "SPY", "us", bars, observed,
        date(2026, 11, 27),
        fetch_index=lambda _s: index_bars, missed_path=missed,
        excluded_call_ids=frozenset())
    assert settled == 1
    assert decision_log.load_calls(path)[0]["status"] == "settled"
    assert not (tmp_path / FOLD_HISTORY_FILE).exists()


# --- publish invariant -------------------------------------------------------

def test_publish_invariant_accepts_fold_history_extension(tmp_path):
    remote = tmp_path / "remote"
    remote.mkdir()
    local = tmp_path / "local"
    local.mkdir()
    from toolkit.fold_history import append_fold_row

    remote_fold = remote / FOLD_HISTORY_FILE
    append_fold_row(remote_fold, {
        "prediction_date": "2026-12-15", "symbol": "SPY",
        "rule_id": RULE_ID, "rule_version": "1.1.0", "p_up_raw": 0.6,
        "realised_direction": "up", "horizon_days": 5,
        "source": "forward", "training_window_bars": 1008})
    local_fold = local / FOLD_HISTORY_FILE
    local_fold.write_bytes(remote_fold.read_bytes())
    append_fold_row(local_fold, {
        "prediction_date": "2026-12-15", "symbol": "AAPL",
        "rule_id": RULE_ID, "rule_version": "1.1.0", "p_up_raw": 0.4,
        "realised_direction": "down", "horizon_days": 5,
        "source": "forward", "training_window_bars": 1008})
    # Appending one row to the remote tip: no raise.
    _daily._check_publish_invariant([local_fold], remote)


def test_publish_invariant_refuses_tampered_fold_history(tmp_path):
    remote = tmp_path / "remote"
    remote.mkdir()
    local = tmp_path / "local"
    local.mkdir()
    from toolkit.fold_history import append_fold_row

    remote_fold = remote / FOLD_HISTORY_FILE
    append_fold_row(remote_fold, {
        "prediction_date": "2026-12-15", "symbol": "SPY",
        "rule_id": RULE_ID, "rule_version": "1.1.0", "p_up_raw": 0.6,
        "realised_direction": "up", "horizon_days": 5,
        "source": "forward", "training_window_bars": 1008})
    local_fold = local / FOLD_HISTORY_FILE
    lines = remote_fold.read_text(encoding="utf-8").splitlines()
    edited = json.loads(lines[0])
    edited["p_up_raw"] = 0.9333
    local_fold.write_text(json.dumps(edited, sort_keys=True) + "\n",
                          encoding="utf-8")
    try:
        _daily._check_publish_invariant([local_fold], remote)
    except RuntimeError as exc:
        assert "fold-history.jsonl" in str(exc)
    else:
        raise AssertionError("tampered fold history was accepted")
