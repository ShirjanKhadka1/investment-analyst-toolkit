"""Volatility-ledger symbol gap (Round 22, PR 22.1): diagnosis + fix.

Diagnosis (read from missed_days.jsonl on the data branch,
47 rows, 28 Nov-9 Dec 2026, BEFORE any fix was written):
- SPY / AAPL / VT: 0 forecasts. 10 of 11 missed days each are
  "only 251 closes available, need 253" — the runner fetched
  Yahoo 1y (~251 NYSE bars) while the protocol fixes the fetch
  range at 2y ("only the last 253 closes are used",
  docs/volatility-ledger-protocol.md). A rolling 1y window can
  never reach 253 for a 5-day market. The 11th miss each is a
  mid-session "bar ... is incomplete" (2 Dec run fired 17:43
  UTC, NYSE still open).
- NIFTYBEES.NS: 0 forecasts. Same window cause (246-247 NSE
  bars in 1y; 9 of 11 misses) + 2 mid-session bar-incomplete
  (8, 9 Dec runs fired before the NSE close, 10:00 UTC).
- ISF.L: 15 forecasts (5 days). Marginal: 1y LSE window hovers
  at 252-253 (1 miss at 252) + 2 mid-session bar-incomplete
  (1, 4 Dec, before the LSE close, 16:30 UTC).
- BTC-USD / EURUSD=X: healthy (27 / 24 forecasts). A 1y fetch
  clears 253 for daily / FX bars (~365 / ~261).

Fix (scripts/volatility_ledger_daily.py, nothing else):
- The default fetch is now ``_fetch_2y`` (Yahoo range "2y",
  same shape as the track-record runner's ``_fetch_with_volumes_5y``,
  Round 21.3). Only the trailing 253 closes are used, so a
  longer history changes no model input.
- ``_entry_bar`` now falls back to the previous bar — the last
  COMPLETE bar — for every profile when the last bar is still in
  progress (equities as well as crypto/FX), matching the runner's
  own "take the last COMPLETE bar" rule. A forecast is never
  logged from a partial bar; a series with no complete bar at all
  is still a missed day.

No network: every price series is deterministic fixture data.
The models (naive/ewma/garch_lite), the 253-close window and the
ledger schema are unchanged — see test_window_uses_trailing_253_only.
"""
import importlib.util
import inspect
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from toolkit import volatility as vol
from toolkit import volatility_ledger as vl

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_daily = _load_module("volatility_ledger_daily",
                      REPO_ROOT / "scripts" / "volatility_ledger_daily.py")
run_day = _daily.run_day
_entry_bar = _daily._entry_bar
RefusedRunError = _daily.RefusedRunError

END = date(2026, 12, 9)  # Wednesday, the last live ledger date
AFTER_CLOSE = datetime(2026, 12, 9, 23, 0, tzinfo=timezone.utc)


def _trading_days(end, count):
    """``count`` Mon-Fri dates ending on ``end``."""
    days = []
    day = end
    while len(days) < count:
        if day.weekday() < 5:
            days.append(day)
        day -= timedelta(days=1)
    return sorted(days)


def _calendar_days(end, count):
    return [end - timedelta(days=i) for i in range(count - 1, -1, -1)]


def _series(dates):
    # Deterministic positive closes; exact values are irrelevant,
    # only the count and the dates matter.
    return [(d.isoformat(), 100.0 * (1.001 ** i))
            for i, d in enumerate(dates)]


def _fake_fetch(counts):
    def fetch(symbol, kind):
        return {"pairs": counts[symbol], "source": "frozen-fixture"}
    return fetch


def _missed_rows(path):
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _forecasts_by_symbol(path):
    counts = {symbol: 0 for symbol in vl.WATCHLIST}
    for forecast in vl.load_forecasts(path):
        counts[forecast["symbol"]] += 1
    return counts


# Frozen 1y-length series: what the runner's old 1y Yahoo fetch
# returned per symbol (counts from the live missed-days file).
ONE_YEAR = {
    "SPY": _series(_trading_days(END, 251)),
    "AAPL": _series(_trading_days(END, 251)),
    "VT": _series(_trading_days(END, 251)),
    "NIFTYBEES.NS": _series(_trading_days(END, 247)),
    "ISF.L": _series(_trading_days(END, 252)),
    "EURUSD=X": _series(_trading_days(END, 261)),
    "BTC-USD": _series(_calendar_days(END, 365)),
}

# Frozen 2y-length series: what the fixed 2y fetch returns.
TWO_YEAR = {
    "SPY": _series(_trading_days(END, 500)),
    "AAPL": _series(_trading_days(END, 500)),
    "VT": _series(_trading_days(END, 500)),
    "NIFTYBEES.NS": _series(_trading_days(END, 490)),
    "ISF.L": _series(_trading_days(END, 500)),
    "EURUSD=X": _series(_trading_days(END, 520)),
    "BTC-USD": _series(_calendar_days(END, 730)),
}


# --- reproduction: the live misses, on frozen data ---------------------

def test_1y_length_series_reproduces_live_misses(tmp_path):
    """The guard still refuses a short window — verbatim live reasons.

    This is the reproduction fixture: with 1y-length series the
    unfixed runner and the fixed runner agree (the fix is the
    fetch range, not a weaker window), so the missed reasons must
    match missed_days.jsonl on the data branch exactly.
    """
    ledger = tmp_path / "ledger.jsonl"
    missed = tmp_path / "missed.jsonl"
    summary = run_day(ledger, missed, "2026-12-09",
                      fetch=_fake_fetch(ONE_YEAR), now=AFTER_CLOSE)
    assert summary["forecasts_logged"] == 6
    assert summary["missed_days"] == 5
    reasons = {(row["symbol"], row["reason"])
               for row in _missed_rows(missed)}
    assert reasons == {
        ("SPY", ("only 251 closes available, need 253 — no forecast "
                  "from a shorter window")),
        ("AAPL", ("only 251 closes available, need 253 — no forecast "
                  "from a shorter window")),
        ("VT", ("only 251 closes available, need 253 — no forecast "
                "from a shorter window")),
        ("NIFTYBEES.NS", ("only 247 closes available, need 253 — no "
                           "forecast from a shorter window")),
        ("ISF.L", ("only 252 closes available, need 253 — no forecast "
                   "from a shorter window")),
    }
    assert _forecasts_by_symbol(ledger) == {
        "SPY": 0, "AAPL": 0, "VT": 0, "NIFTYBEES.NS": 0, "ISF.L": 0,
        "EURUSD=X": 3, "BTC-USD": 3}


# --- fix 1: the 2y fetch restores the missing symbols ------------------

def test_2y_length_series_restores_all_seven(tmp_path):
    """Given a 2y-length fetch, every watchlist symbol forecasts."""
    ledger = tmp_path / "ledger.jsonl"
    missed = tmp_path / "missed.jsonl"
    summary = run_day(ledger, missed, "2026-12-09",
                      fetch=_fake_fetch(TWO_YEAR), now=AFTER_CLOSE)
    assert summary["forecasts_logged"] == 21
    assert summary["missed_days"] == 0
    assert _forecasts_by_symbol(ledger) == {
        symbol: 3 for symbol in vl.WATCHLIST}
    assert _missed_rows(missed) == []


def test_default_fetch_is_2y(monkeypatch):
    """The runner's default fetch asks Yahoo for range "2y"."""
    calls = []

    def fake_fetch_prices_with_volumes(symbol, kind="stock", range_="1y"):
        calls.append((symbol, kind, range_))
        return {"pairs": [], "source": "stub"}

    monkeypatch.setattr(
        _daily, "fetch_prices_with_volumes",
        fake_fetch_prices_with_volumes)
    _daily._fetch_2y("SPY", "stock")
    assert calls == [("SPY", "stock", "2y")]
    assert inspect.signature(run_day).parameters["fetch"].default \
        is _daily._fetch_2y


def test_window_uses_trailing_253_only(tmp_path):
    """A longer fetch changes no model input: only the last 253 closes.

    The logged variance for each model must equal the variance
    computed from exactly the trailing 253 closes of the 500-close
    series — the same 252 returns as before the fix.
    """
    ledger = tmp_path / "ledger.jsonl"
    missed = tmp_path / "missed.jsonl"
    run_day(ledger, missed, "2026-12-09",
            fetch=_fake_fetch(TWO_YEAR), now=AFTER_CLOSE)
    closes = [close for _, close in TWO_YEAR["SPY"][-253:]]
    returns = vol.log_returns(closes)
    for forecast in vl.load_forecasts(ledger):
        if forecast["symbol"] != "SPY":
            continue
        assert forecast["forecast_variance"] == vol.forecast_variance(
            forecast["model"], returns)
        assert forecast["origin_date"] == "2026-12-09"


# --- fix 2: the last COMPLETE bar, for every profile -------------------

def test_mid_session_equity_falls_back_to_last_complete_bar(tmp_path):
    """The 2 Dec live miss, fixed: a mid-session run logs from yesterday.

    At 17:00 UTC the NYSE session (close 21:00 UTC) is still open,
    so the 2026-12-09 SPY bar is in progress. The entry bar must be
    2026-12-08 — never a forecast from the partial bar, never a
    missed day when a complete bar exists.
    """
    long_series = {symbol: _series(_trading_days(END, 300))
                   for symbol in vl.WATCHLIST}
    ledger = tmp_path / "ledger.jsonl"
    missed = tmp_path / "missed.jsonl"
    summary = run_day(
        ledger, missed, "2026-12-09", fetch=_fake_fetch(long_series),
        now=datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc))
    assert summary["missed_days"] == 0
    assert _forecasts_by_symbol(ledger)["SPY"] == 3
    origins = {f["origin_date"] for f in vl.load_forecasts(ledger)
               if f["symbol"] == "SPY"}
    assert origins == {"2026-12-08"}
    assert all(f["forecast_date"] == "2026-12-09"
               for f in vl.load_forecasts(ledger)
               if f["symbol"] == "SPY")
    assert not any(row["symbol"] == "SPY"
                   for row in _missed_rows(missed))


@pytest.mark.parametrize("symbol,now", [
    ("SPY", datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc)),
    ("ISF.L", datetime(2026, 12, 9, 11, 0, tzinfo=timezone.utc)),
    ("NIFTYBEES.NS", datetime(2026, 12, 9, 7, 0, tzinfo=timezone.utc)),
])
def test_mid_session_fallback_per_profile(tmp_path, symbol, now):
    """Each market falls back when its own session is still open.

    17:00 UTC is mid-session in New York (close 21:00 UTC),
    11:00 UTC is mid-session in London (close 16:30 UTC) and
    07:00 UTC is mid-session in Mumbai (close 10:00 UTC).
    """
    long_series = {name: _series(_trading_days(END, 300))
                   for name in vl.WATCHLIST}
    ledger = tmp_path / "ledger.jsonl"
    missed = tmp_path / "missed.jsonl"
    run_day(ledger, missed, "2026-12-09",
            fetch=_fake_fetch(long_series), now=now)
    assert _forecasts_by_symbol(ledger)[symbol] == 3
    origins = {f["origin_date"] for f in vl.load_forecasts(ledger)
               if f["symbol"] == symbol}
    assert origins == {"2026-12-08"}
    assert not any(row["symbol"] == symbol
                   for row in _missed_rows(missed))


def test_mid_session_single_bar_is_still_a_missed_day(tmp_path):
    """No complete bar at all is still a missed day, never a forecast."""
    one_bar = {"SPY": [("2026-12-09", 100.0)],
               "AAPL": _series(_trading_days(END, 300)),
               "VT": _series(_trading_days(END, 300)),
               "NIFTYBEES.NS": _series(_trading_days(END, 300)),
               "ISF.L": _series(_trading_days(END, 300)),
               "EURUSD=X": _series(_trading_days(END, 300)),
               "BTC-USD": _series(_calendar_days(END, 365))}
    ledger = tmp_path / "ledger.jsonl"
    missed = tmp_path / "missed.jsonl"
    run_day(ledger, missed, "2026-12-09", fetch=_fake_fetch(one_bar),
            now=datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc))
    assert _forecasts_by_symbol(ledger)["SPY"] == 0
    reasons = {row["reason"] for row in _missed_rows(missed)
               if row["symbol"] == "SPY"}
    assert reasons == {("no complete bar exists — the only bar is "
                        "in progress")}


def test_crypto_fallback_unchanged(tmp_path):
    """BTC-USD still drops today's in-progress bar (pre-existing rule)."""
    ledger = tmp_path / "ledger.jsonl"
    missed = tmp_path / "missed.jsonl"
    run_day(ledger, missed, "2026-12-09",
            fetch=_fake_fetch(TWO_YEAR),
            now=datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc))
    origins = {f["origin_date"] for f in vl.load_forecasts(ledger)
               if f["symbol"] == "BTC-USD"}
    assert origins == {"2026-12-08"}


def test_fallback_forecast_scores_on_next_bar(tmp_path):
    """A forecast logged from the fallback bar scores when its next bar arrives."""
    day1 = {symbol: _series(_trading_days(END, 300))
            for symbol in vl.WATCHLIST}
    day1["BTC-USD"] = _series(_calendar_days(END, 365))
    ledger = tmp_path / "ledger.jsonl"
    missed = tmp_path / "missed.jsonl"
    run_day(ledger, missed, "2026-12-09", fetch=_fake_fetch(day1),
            now=datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc))
    day1_ids = {f["forecast_id"] for f in vl.load_forecasts(ledger)
                if f["symbol"] == "SPY"}
    assert len(day1_ids) == 3
    end2 = date(2026, 12, 10)
    day2 = {symbol: _series(_trading_days(end2, 301))
            for symbol in vl.WATCHLIST}
    day2["BTC-USD"] = _series(_calendar_days(end2, 366))
    summary = run_day(ledger, missed, "2026-12-10",
                      fetch=_fake_fetch(day2),
                      now=datetime(2026, 12, 10, 23, 0,
                                   tzinfo=timezone.utc))
    assert summary["forecasts_scored"] == 21
    scored_ids = {row["forecast_id"] for row in vl.load_rows(ledger)
                  if row.get("record_type") == "score"}
    assert day1_ids <= scored_ids
    assert vl.verify_ledger(ledger) == []


# --- _entry_bar units (stubbed completeness, deterministic) -------------

def _stub_bar_complete(complete_dates):
    def fn(bar_date, profile_key, now):
        return bar_date in complete_dates
    return fn


def test_entry_bar_complete_last_bar_returns_it():
    pairs = [("2026-12-08", 100.0), ("2026-12-09", 101.0)]
    now = datetime(2026, 12, 9, 23, 0, tzinfo=timezone.utc)
    assert _entry_bar(pairs, "us",
                      _stub_bar_complete({"2026-12-08", "2026-12-09"}),
                      now) == ("2026-12-09", 101.0, None)


def test_entry_bar_incomplete_last_bar_returns_previous():
    pairs = [("2026-12-08", 100.0), ("2026-12-09", 101.0)]
    now = datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc)
    assert _entry_bar(pairs, "us",
                      _stub_bar_complete({"2026-12-08"}),
                      now) == ("2026-12-08", 100.0, None)


def test_entry_bar_incomplete_only_bar_is_missed():
    pairs = [("2026-12-09", 101.0)]
    now = datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc)
    assert _entry_bar(pairs, "us",
                      _stub_bar_complete(set()),
                      now) == (None, None, ("no complete bar exists — "
                              "the only bar is in progress"))


def test_entry_bar_empty_series_is_missed():
    now = datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc)
    assert _entry_bar([], "us",
                      _stub_bar_complete(set()),
                      now) == (None, None, "no bars fetched")


def test_entry_bar_unknown_session_refuses():
    pairs = [("2026-12-08", 100.0), ("2026-12-09", 101.0)]
    now = datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc)

    def unknown(bar_date, profile_key, now):
        return None

    with pytest.raises(RefusedRunError, match="session state unknown"):
        _entry_bar(pairs, "us", unknown, now)
