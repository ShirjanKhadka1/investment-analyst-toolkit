"""Forward-clock diagnostics tests (Round 27, PR 27.3; protocol §27.3).

Synthetic only — no network, no live prices, no live call logged.
``run_day`` is driven with an injected fake fetch returning canned
pairs plus volumes, the shape ``fetch_prices_with_volumes`` returns
(the pattern of ``tests/test_knn15_5d_forward.py``). Each test pins
one pre-registered diagnostic reason in the run summary's additive
``forward_clock_diagnostics`` mapping, and that the logged calls
themselves are exactly what the pre-27.3 runner would have logged.
"""
import importlib.util
import json
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from toolkit.decision_log import load_calls, settle_call, write_call
from toolkit.direction_rules import TICKER_RULES

REPO_ROOT = Path(__file__).resolve().parent.parent
SYMBOLS = ["SPY", "AAPL", "VT", "NIFTYBEES.NS", "ISF.L",
           "EURUSD=X", "BTC-USD"]
AS_OF = date(2026, 12, 8)  # Tuesday
NOW = datetime(2026, 12, 8, 22, 0, tzinfo=timezone.utc)


def _load_daily_script():
    spec = importlib.util.spec_from_file_location(
        "track_record_daily",
        REPO_ROOT / "scripts" / "track_record_daily.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_daily = _load_daily_script()
run_day = _daily.run_day


def _series(end=date(2026, 12, 9), seed=20261209):
    """Weekday (date, close) bars from 2022-01-03, positive volumes.

    ~1285 bars to Dec 2026: above the 1008-bar training window.
    """
    rng = random.Random(seed)
    dates = []
    day = date(2022, 1, 3)
    while day <= end:
        if day.weekday() < 5:
            dates.append(day)
        day += timedelta(days=1)
    bars, price = [], 100.0
    for d in dates:
        price *= (1.0 + rng.gauss(0.0, 0.01))
        bars.append((d.isoformat(), price))
    volumes = {d.isoformat(): 1_000_000.0 + i
               for i, d in enumerate(dates)}
    return bars, volumes


def _fetch(modes=None):
    """Fake fetch; ``modes`` maps symbol -> shape override.

    Default: full bars + positive volumes. Modes: ``zero_volumes``
    (the EURUSD=X shape), ``no_volumes``, ``missing_entry_volume``,
    ``short`` (500 trailing bars, volumes supplied), ``tiny``
    (10 trailing bars), ``stale`` (bars end 2026-12-02), ``fail``.
    Index symbols (^GSPC etc.) get the default shape.
    """
    modes = modes or {}
    cache = {}

    def fetch(symbol, kind="stock"):
        mode = modes.get(symbol)
        if mode == "fail":
            raise RuntimeError(f"synthetic fetch failure for {symbol}")
        seed = 20261209 + (SYMBOLS.index(symbol)
                           if symbol in SYMBOLS else 99)
        if seed not in cache:
            cache[seed] = _series(seed=seed)
        bars, volumes = cache[seed]
        if mode == "stale":
            bars = [b for b in bars if b[0] <= "2026-12-02"]
            volumes = {d: v for d, v in volumes.items()
                       if d <= "2026-12-02"}
        elif mode in ("short", "tiny"):
            n = 500 if mode == "short" else 10
            bars = [b for b in bars
                    if b[0] <= AS_OF.isoformat()][-n:]
            keep = {b[0] for b in bars}
            volumes = {d: v for d, v in volumes.items() if d in keep}
        result = {"pairs": bars, "source": "yahoo"}
        if mode == "no_volumes":
            pass
        elif mode == "zero_volumes":
            result["volumes"] = {d: 0.0 for d in volumes}
        elif mode == "missing_entry_volume":
            # Entry bar at AS_OF is 2026-12-08 for equities; drop it.
            result["volumes"] = {d: v for d, v in volumes.items()
                                 if d != AS_OF.isoformat()}
        else:
            result["volumes"] = volumes
        return result

    return fetch


def _run(tmp_path, fetch, as_of=AS_OF, now=NOW):
    calls = tmp_path / "calls.jsonl"
    if not calls.exists():
        calls.write_text("", encoding="utf-8")
    summary = run_day(calls, tmp_path / "out.md", tmp_path / "bars",
                      tmp_path / "missed.jsonl", as_of, fetch=fetch,
                      now=now)
    return summary, load_calls(calls)


def _diag(summary, symbol):
    return summary["forward_clock_diagnostics"][symbol]


# --- taxonomy / summary shape -------------------------------------------------

def test_diagnostics_cover_every_watchlist_symbol(tmp_path):
    summary, _calls = _run(tmp_path, _fetch({"EURUSD=X": "zero_volumes"}))
    diagnostics = summary["forward_clock_diagnostics"]
    assert list(diagnostics) == SYMBOLS
    for entry in diagnostics.values():
        assert entry["reason"] in _daily.FORWARD_CLOCK_REASONS
        assert entry["outcome"] in ("model_call_made",
                                    "price_rule_fallback", "no_call")
    # The summary stays JSON-serialisable (it is printed by main()).
    json.dumps(summary)
    # Pre-existing fields are preserved alongside the additive one.
    for field in ("as_of", "calls_logged", "calls_settled",
                  "missed_days", "provisional_logged", "head_hash",
                  "run_started_utc", "last_bar_date", "n_settled"):
        assert field in summary


def test_model_abstention_classifier_gate_order():
    """Volumes gates precede the bar-count gate, as in the model."""
    bars, volumes = _series()
    classify = _daily._model_abstention_reason
    assert classify(bars, volumes) is None
    assert classify(bars, None) == "missing_volumes"
    assert classify(bars[:500], None) == "missing_volumes"
    assert classify(bars, {}) == "missing_entry_bar_volume"
    assert classify(bars, {d: 0.0 for d in volumes}) == \
        "zero_entry_bar_volume"
    assert classify(bars[:1007], volumes) == "fewer_than_1008_bars"
    negative = dict(volumes, **{bars[-1][0]: -1.0})
    assert classify(bars, negative) == "model_abstention_other"
    boolean = dict(volumes, **{bars[-1][0]: True})
    assert classify(bars, boolean) == "model_abstention_other"


# --- model success / price-rule fallback --------------------------------------

def test_model_call_made_diagnostic(tmp_path):
    summary, calls = _run(tmp_path, _fetch({"EURUSD=X": "zero_volumes"}))
    assert summary["calls_logged"] == 7
    for symbol in SYMBOLS:
        if symbol == "EURUSD=X":
            continue
        entry = _diag(summary, symbol)
        assert entry["reason"] == "model_call_made"
        assert entry["outcome"] == "model_call_made"
        assert entry["model_abstention_reason"] is None
        assert entry["fallback_rule_id"] is None
        assert entry["detail"]["bars_visible"] >= 1008
        assert 0.0 < entry["detail"]["p_up"] < 1.0
    assert {c["symbol"]: c["rule_id"] for c in calls
            if c["symbol"] != "EURUSD=X"} == \
        {s: "knn15_5d" for s in SYMBOLS if s != "EURUSD=X"}


def test_zero_entry_bar_volume_eurusd_shape(tmp_path):
    """EURUSD=X: volumes mapping present, every value exactly 0.0."""
    summary, calls = _run(tmp_path, _fetch({"EURUSD=X": "zero_volumes"}))
    entry = _diag(summary, "EURUSD=X")
    assert entry["reason"] == "zero_entry_bar_volume"
    assert entry["outcome"] == "price_rule_fallback"
    assert entry["model_abstention_reason"] == "zero_entry_bar_volume"
    assert entry["fallback_rule_id"] == "mom20_sign"
    assert entry["detail"]["entry_volume"] == 0.0
    fx = next(c for c in calls if c["symbol"] == "EURUSD=X")
    assert fx["rule_id"] == "mom20_sign"
    assert fx["confidence"] == 0.5  # neutral prior, unchanged


def test_missing_volumes_falls_back_to_price_rule(tmp_path):
    summary, calls = _run(tmp_path, _fetch({"SPY": "no_volumes"}))
    entry = _diag(summary, "SPY")
    assert entry["reason"] == "missing_volumes"
    assert entry["outcome"] == "price_rule_fallback"
    assert entry["fallback_rule_id"] == TICKER_RULES["SPY"]
    assert entry["detail"]["entry_volume"] is None
    spy = next(c for c in calls if c["symbol"] == "SPY")
    assert spy["rule_id"] == "sma50_trend"
    assert spy["confidence"] == 0.5


def test_missing_entry_bar_volume(tmp_path):
    summary, _calls = _run(
        tmp_path, _fetch({"SPY": "missing_entry_volume"}))
    entry = _diag(summary, "SPY")
    assert entry["reason"] == "missing_entry_bar_volume"
    assert entry["outcome"] == "price_rule_fallback"
    assert entry["fallback_rule_id"] == "sma50_trend"


def test_fewer_than_1008_bars(tmp_path):
    summary, calls = _run(tmp_path, _fetch({"SPY": "short"}))
    entry = _diag(summary, "SPY")
    assert entry["reason"] == "fewer_than_1008_bars"
    assert entry["outcome"] == "price_rule_fallback"
    assert entry["detail"]["bars_visible"] == 500
    spy = next(c for c in calls if c["symbol"] == "SPY")
    assert spy["rule_id"] == "sma50_trend"


def test_model_abstention_other_when_model_still_abstains(
        tmp_path, monkeypatch):
    """Gates pass but the model abstains (the P(up) == 0.5 branch)."""
    monkeypatch.setattr(_daily.knn15_rule, "knn15_5d_call",
                        lambda bars, volumes: None)
    summary, calls = _run(tmp_path, _fetch())
    entry = _diag(summary, "SPY")
    assert entry["reason"] == "model_abstention_other"
    assert entry["outcome"] == "price_rule_fallback"
    assert entry["fallback_rule_id"] == "sma50_trend"
    assert all(c["rule_id"] != "knn15_5d" for c in calls)


def test_price_rule_itself_abstained(tmp_path):
    """10 bars: model short of 1008, sma50 short of its 50 closes."""
    summary, calls = _run(tmp_path, _fetch({"SPY": "tiny"}))
    entry = _diag(summary, "SPY")
    assert entry["reason"] == "price_rule_abstained"
    assert entry["outcome"] == "no_call"
    assert entry["model_abstention_reason"] == "fewer_than_1008_bars"
    assert entry["fallback_rule_id"] == "sma50_trend"
    assert [c for c in calls if c["symbol"] == "SPY"] == []


# --- slot discipline ------------------------------------------------------------

def test_open_counting_call_blocking(tmp_path):
    fetch = _fetch({"EURUSD=X": "zero_volumes"})
    summary1, calls1 = _run(tmp_path, fetch)
    assert summary1["calls_logged"] == 7
    summary2, calls2 = _run(
        tmp_path, fetch, as_of=date(2026, 12, 9),
        now=datetime(2026, 12, 9, 22, 0, tzinfo=timezone.utc))
    assert summary2["calls_logged"] == 0
    assert len(calls2) == len(calls1) == 7
    for symbol in SYMBOLS:
        entry = _diag(summary2, symbol)
        assert entry["reason"] == "open_counting_call_blocking", symbol
        assert entry["outcome"] == "no_call"
        assert entry["detail"]["call_date"] == "2026-12-08"


def test_already_logged_that_day_idempotence(tmp_path):
    fetch = _fetch({"EURUSD=X": "zero_volumes"})
    summary1, calls1 = _run(tmp_path, fetch)
    assert summary1["calls_logged"] == 7
    summary2, calls2 = _run(tmp_path, fetch)  # same as_of, same now
    assert summary2["calls_logged"] == 0
    assert [c["call_id"] for c in calls2] == \
        [c["call_id"] for c in calls1]
    for symbol in SYMBOLS:
        entry = _diag(summary2, symbol)
        assert entry["reason"] == "already_logged_that_day", symbol
        assert entry["outcome"] == "no_call"
        assert entry["detail"]["call_id"] is not None


def test_cooldown_not_yet_due(tmp_path):
    """Settled SPY call, next due date still ahead: cooldown."""
    calls_path = tmp_path / "calls.jsonl"
    seeded = write_call(calls_path, {
        "date": "2026-12-04", "symbol": "SPY", "exchange": "NYSE Arca",
        "profile": "us", "persona": "etf_index",
        "rule_id": "sma50_trend", "rule_version": "1.0.0",
        "rule_code_hash": "0" * 64, "expected": "up",
        "horizon_days": 5, "entry_close": 100.0,
        "bar_date": "2026-12-04", "bar_complete": True,
        "provisional": False, "confidence": 0.5,
        "confidence_basis": "27.3 fixture call", "sources": ["yahoo"],
        "thesis": "27.3 fixture call", "prev_5d_return": 0.01})
    settle_call(calls_path, seeded["call_id"], 101.0, 100.0, 0.0,
                "yahoo:^GSPC", "2026-12-09")
    summary, calls = _run(tmp_path, _fetch())
    entry = _diag(summary, "SPY")
    assert entry["reason"] == "cooldown_not_yet_due"
    assert entry["outcome"] == "no_call"
    assert entry["detail"]["latest_bar_date"] == "2026-12-04"
    # 2026-12-04 (Fri) + 5 trading days = 2026-12-11 (Fri).
    assert entry["detail"]["next_due_date"] == "2026-12-11"
    assert [c for c in calls if c["symbol"] == "SPY"
            and c["date"] == "2026-12-08"] == []


# --- fetch / staleness ------------------------------------------------------------

def test_fetch_failure(tmp_path):
    summary, calls = _run(tmp_path, _fetch({"SPY": "fail"}))
    entry = _diag(summary, "SPY")
    assert entry["reason"] == "fetch_failure"
    assert entry["outcome"] == "no_call"
    assert "synthetic fetch failure" in entry["detail"]["error"]
    assert summary["missed_days"] == 1
    assert summary["last_bar_date"]["SPY"] is None
    assert [c for c in calls if c["symbol"] == "SPY"] == []
    # Other symbols are unaffected.
    assert _diag(summary, "AAPL")["reason"] == "model_call_made"


def test_stale_bars(tmp_path):
    summary, calls = _run(tmp_path, _fetch({"SPY": "stale"}))
    entry = _diag(summary, "SPY")
    assert entry["reason"] == "stale_bars"
    assert entry["outcome"] == "no_call"
    assert entry["detail"]["entry_bar_date"] == "2026-12-02"
    assert entry["detail"]["latest_completed_bar_date"] == "2026-12-08"
    assert [c for c in calls if c["symbol"] == "SPY"] == []
    missed = [json.loads(line) for line in
              (tmp_path / "missed.jsonl").read_text(
                  encoding="utf-8").splitlines() if line.strip()]
    assert any(r["symbol"] == "SPY" and "stale bars" in r["reason"]
               for r in missed)
